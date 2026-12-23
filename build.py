"""Build the public Satya preview from the published asset list."""

from pathlib import Path
from shutil import copy2, copytree

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
PUBLIC_FILES = (
    "index.html", "home.css", "home.js", "workbench.html", "app.js",
    "demo.js", "style.css", "satya-mark.png", "product-requirements.html",
    "genlayer-research.html", "amendment-review.html", "amendment-review.js",
    "research.html",
)
LEGACY_INTERNAL_EXPORTS = ("裁决器产品PRD.md", "GenLayer产品调研.md")


def main():
    DIST.mkdir(exist_ok=True)
    for name in LEGACY_INTERNAL_EXPORTS:
        (DIST / name).unlink(missing_ok=True)
    for name in PUBLIC_FILES:
        copy2(ROOT / name, DIST / name)
    copytree(ROOT / "assets", DIST / "assets", dirs_exist_ok=True)


if __name__ == "__main__":
    main()
