"""Prepare a versioned US Code corpus and fit a byte BPE using training chapters only."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

import numpy as np
from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

TITLES = (9, 11, 15, 17, 28, 35)
RELEASE = "119-149"
ORIGIN = "https://uscode.house.gov/download/releasepoints/us/pl/119/149/"
EXCLUDE = {"notes", "note", "sourceCredit", "toc", "annotation", "editorialNote", "br"}
BOUNDARY = "<|section|>"
SPLITS = ("train", "valid", "test")
# Exact intersection with the previous review experiment's validation and test
# sections. Freeze the eight IDs to reproduce this corpus without that experiment.
RESERVED = {
    "/us/usc/t15/s1022f", "/us/usc/t15/s2311", "/us/usc/t15/s2611", "/us/usc/t15/s638",
    "/us/usc/t15/s6614", "/us/usc/t15/s78o–10", "/us/usc/t15/s78pp", "/us/usc/t15/s78q–1",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def body(element):
    """Preserve inline references and punctuation while removing editorial matter."""
    if element.tag in EXCLUDE or element.get("status"):
        return ""
    parts = [element.text or ""]
    for child in element:
        if child.tag in {"num", "heading", "p", "chapeau", "content", "continuation"}:
            parts.append(" ")
        parts.append(body(child))
        if child.tag in {"num", "heading"}:
            parts.append(" ")
        parts.append(child.tail or "")
    return "".join(parts)


def sections(element, chapter=None):
    if element.tag in EXCLUDE or element.get("status"):
        return
    if element.tag == "chapter":
        chapter = element.get("identifier")
    if element.tag == "section":
        sid = element.get("identifier", "")
        if chapter and re.fullmatch(r"/us/usc/t[0-9]+/s[^/]+", sid):
            text = " ".join(body(element).split())
            yield sid, chapter, text
        return
    for child in element:
        yield from sections(child, chapter)


def extract(sources, reproduce_v1):
    metadata = {"release": RELEASE, "archives": {}, "excluded": Counter()}
    rows = []
    seen_ids, fingerprints = Counter(), set()
    for title in TITLES:
        name = f"xml_usc{title:02d}@{RELEASE}.zip"
        archive = sources / name
        metadata["archives"][name] = {"sha256": sha(archive.read_bytes()), "url": ORIGIN + name}
        with ZipFile(archive) as zipped:
            root = ET.fromstring(zipped.read(f"usc{title:02d}.xml"))
        for node in root.iter():
            node.tag = node.tag.split("}")[-1]
        for sid, chapter, text in sections(root):
            if sid in RESERVED or len(text) < 80:
                reason = "previous_holdout" if sid in RESERVED else "short"
                metadata["excluded"][reason] += 1
                continue
            fingerprint = sha(re.sub(r"^§\s*\S+\s*", "", text).casefold().encode())
            if fingerprint in fingerprints or (reproduce_v1 and sid in seen_ids):
                metadata["excluded"]["duplicate"] += 1
                continue
            seen_ids[sid] += 1
            fingerprints.add(fingerprint)
            row = dict(section=sid, chapter=chapter, title=title, text=text, digest=fingerprint)
            if seen_ids[sid] > 1:
                row["occurrence"] = seen_ids[sid]
            rows.append(row)
    return rows, metadata


def partition(rows):
    # Assign whole chapters, keeping at least one for each split within every title.
    groups = {}
    for title in TITLES:
        chapters = {r["chapter"] for r in rows if r["title"] == title}
        if len(chapters) < 3:
            raise ValueError(f"Insufficient chapters in title {title}")
        count = max(1, round(len(chapters) * 0.07))
        for index, chapter in enumerate(sorted(chapters, key=lambda x: sha(x.encode()))):
            if index < count:
                groups[chapter] = "test"
            elif index < count * 2:
                groups[chapter] = "valid"
            else:
                groups[chapter] = "train"
    return {name: [r for r in rows if groups[r["chapter"]] == name] for name in SPLITS}


def prepare(sources, output, reproduce_v1):
    rows, meta = extract(sources, reproduce_v1)
    data = partition(rows)
    output.mkdir(exist_ok=False, parents=True)
    tokenizer = Tokenizer(models.BPE())
    tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False, use_regex=True)
    tokenizer.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=8192, min_frequency=3, show_progress=False,
        special_tokens=[BOUNDARY], initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
    )
    tokenizer.train_from_iterator((r["text"] for r in data["train"]), trainer=trainer)
    tokenizer.save(str(output / "tokenizer.json"))
    meta["tokenizer"] = {
        "fit": "train", "size": tokenizer.get_vocab_size(),
        "sha256": sha((output / "tokenizer.json").read_bytes()),
    }
    meta["splits"] = {}
    boundary = tokenizer.token_to_id(BOUNDARY)
    for split, docs in data.items():
        tokens = [boundary]
        with (output / f"{split}.jsonl").open("w") as f:
            for row in docs:
                ids = tokenizer.encode(row["text"]).ids
                if boundary in ids or tokenizer.decode(ids) != row["text"]:
                    raise ValueError(f"Round-trip failed for {row['section']}")
                row["offset"] = len(tokens)
                row["length"] = len(ids)
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                tokens.extend(ids)
                tokens.append(boundary)
        vector = np.asarray(tokens, dtype="<u2")
        vector.tofile(output / f"{split}.bin")
        meta["splits"][split] = {
            "chapters": len({r["chapter"] for r in docs}),
            "sections": len(docs), "tokens": len(tokens),
            "title_sections": dict(Counter(r["title"] for r in docs)),
            "sha256": sha(vector.tobytes()),
        }
    (output / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps(meta["splits"], indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sources", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reproduce-v1", action="store_true",
                        help="Match v1's first-entry-only treatment of duplicate section IDs")
    options = parser.parse_args()
    prepare(options.sources, options.output, options.reproduce_v1)
