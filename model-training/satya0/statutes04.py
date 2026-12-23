"""Independent two-sentence reading check for the frozen US Code corpus.

Each question is judged against the supplied sentences alone. One sentence
supports each grounded answer. Its matched question changes a role or act
without changing the conditions. Silence is unknown, not prohibition.
"""
import json
from pathlib import Path


# Each tuple holds the section, unique prefix, outcome, facts, question frame,
# covered wording and uncovered wording. The prefixes locate verbatim sentences.
_PAIRS = (
    (
        ("t9/s303", "The court may also appoint", "permitted",
         "The agreement specifies how to appoint arbitrators.",
         "How does the text treat {} appointing arbitrators in accordance with those provisions?",
         "the court",
         "an independent trade association"),
        ("t9/s304", "Arbitral decisions or awards made", "prohibited",
         "The award was made in a foreign State that neither ratified nor acceded to the Inter-American Convention.",
         "What status does the text give to {} under this chapter?",
         "recognizing and enforcing that award on the basis of reciprocity",
         "requesting a certified translation of that award"),
    ),
    (
        ("t28/s476", "To ensure uniformity", "required",
         "The semiannual report is the one prepared under subsection (a).",
         "What does the passage establish about {}?",
         "applying the section 481 judicial action classification standards to that report",
         "sending that report to every district judge"),
        ("t11/s108", "If applicable nonbankruptcy law", "prohibited",
         "An agreement set a filing period for the debtor's action. It was open at the petition date. Both the full period including suspensions and two years after the order for relief have now elapsed.",
         "How does the text treat the trustee {} now?",
         "commencing that action",
         "obtaining copies of the agreement"),
    ),
    (
        ("t28/s473", "Nothing in a civil justice expense", "prohibited",
         "The provision of the civil justice expense and delay reduction plan relates to settlement authority under this section.",
         "What is the status of that provision altering {}?",
         "the Attorney General's authority to litigate for the United States",
         "the court's schedule for settlement conferences"),
        ("t28/s1442", "A personal action commenced", "permitted",
         "An alien sued a nonresident federal civil officer who is a State citizen in a personal action in State court. Personal service established jurisdiction.",
         "How does the excerpt treat removal by {} to the federal district and division of service?",
         "the defendant",
         "the plaintiff"),
    ),
    (
        ("t28/s1443", "Any of the following civil actions", "permitted",
         "A State court denies the defendant an equal civil right described in clause (1) in a civil action.",
         "How does the passage treat removal by {} to the federal district and division where the case is pending?",
         "the defendant",
         "the plaintiff"),
        ("t28/s1450", "All injunctions, orders", "required",
         "In the removed action, the district court has neither dissolved nor modified the earlier injunction.",
         "How does the passage treat {}?",
         "keeping that injunction in full force",
         "entering a new injunction on the same terms"),
    ),
    (
        ("t28/s1736", "Extracts from the Journals", "required",
         "The Secretary of the Senate has certified an extract from the Journal of the Senate.",
         "What status does the text assign to {}?",
         "receiving that extract in evidence with the same effect as the original",
         "publishing that extract in a newspaper before trial"),
        ("t28/s1449", "Where a party is entitled", "permitted",
         "A party is entitled to State suit records for federal district court use. The clerk failed to deliver certified copies after demand and payment. An affidavit recites these facts.",
         "How does the passage address {} directing that the record be supplied by affidavit?",
         "the federal district court",
         "a private arbitrator"),
    ),
    (
        ("t28/s1739", "If the certificate is given", "required",
         "A judge issued the certificate in question.",
         "What is the status of {} further authenticating it by certifying the judge's credentials under hand and official seal?",
         "the court clerk",
         "an outside witness acting alone"),
        ("t15/s8221", "If the State of domicile of a ceding", "prohibited",
         "The ceding insurer's NAIC-accredited home State recognizes credit for its ceded risk.",
         "What does the text say about another State {}?",
         "denying that reinsurance credit",
         "requesting a translation of the reinsurance agreement"),
    ),
    (
        ("t28/s1713", "The court may approve a proposed", "prohibited",
         "The proposed settlement obliges a class member to pay counsel more than the member receives. The court has made no written finding about nonmonetary benefits.",
         "How does the passage address the court {}?",
         "approving this settlement",
         "ordering a valuation of the settlement benefits"),
        ("t35/s291", "The owner of a patent may have", "permitted",
         "Two patents claim the same invention. The owner of the patent with the earlier effective filing date derived that invention from the inventor of the other patent.",
         "How does the text address {} seeking relief by civil action against the earlier patent owner?",
         "the owner of the patent with the later effective filing date",
         "a supplier with no patent rights"),
    ),
    (
        ("t35/s161", "Whoever invents or discovers", "permitted",
         "A developer invents and asexually reproduces a distinct new cultivated variety that is not tuber propagated. All conditions of the title are met.",
         "How does the passage treat the developer {}?",
         "obtaining a patent on this plant",
         "registering the plant's name as a trademark"),
        ("t35/s163", "In the case of a plant patent", "required",
         "",
         "What status does the text give to including in a plant patent grant the right to exclude others from {}?",
         "asexually reproducing the plant in the United States",
         "photographing the plant in the United States"),
    ),
    (
        ("t35/s289", "Nothing in this section shall prevent", "prohibited",
         "The patent owner has already recovered all profit from the infringement.",
         "How does the passage treat that owner {}?",
         "recovering the same profit a second time",
         "requesting an itemized account of the profit"),
        ("t35/s164", "The President may by Executive order", "permitted",
         "The Director requests available Department information to implement the plant provisions.",
         "What does the passage say about {} directing the Secretary of Agriculture by Executive order to furnish that information?",
         "the President",
         "a State governor"),
    ),
    (
        ("t28/s1738", "The Acts of the legislature", "required",
         "The document is a copy of an Act of a State legislature.",
         "What does the text establish about {}?",
         "authenticating the copy by affixing that State's seal",
         "filing the copy in a county archive"),
        ("t35/s287", "In the event of failure so to mark", "prohibited",
         "The patentee failed to mark as specified and has no proof that the infringer was notified.",
         "What is the status of the patentee {} in the infringement action?",
         "recovering damages",
         "obtaining a copy of the transcript"),
    ),
    (
        ("t15/s4909", "The Data Bank shall not", "prohibited",
         "A different law bars public disclosure of the information.",
         "What status does the passage give to {}?",
         "including the information in the Data Bank",
         "auditing the security of the Data Bank"),
        ("t15/s4905", "Each executive agency shall", "required",
         "After consulting the Advisory Committee, the Secretary finds these unrestricted public data necessary to operate the National Trade Data Bank.",
         "How does the passage address {} furnishing the Secretary that information for inclusion?",
         "an executive agency",
         "a private data vendor"),
    ),
    (
        ("t15/s4908", "The Secretary shall ensure that", "required",
         "Matching the completeness and timeliness of merchandise sector data is possible.",
         "How does the text treat {} ensuring that service sector data in the Data Bank meet that standard?",
         "the Secretary",
         "a private trade association"),
        ("t15/s1233", "Any manufacturer of automobiles distributed in commerce who willfully fails to affix", "prohibited",
         "A manufacturer distributing cars in commerce willfully failed to attach the section 1232 label to one new car it made.",
         "What status follows for {} for this single failure?",
         "imposing a fine of $1,500",
         "issuing a written warning to the dealership"),
    ),
    (
        ("t15/s7232", "The Comptroller General of the United States shall conduct", "required",
         "",
         "How does this text treat {} studying and reviewing the potential effects of mandatory rotation of registered public accounting firms?",
         "the Comptroller General of the United States",
         "a committee of the firms' clients"),
        ("t15/s7242", "It shall be unlawful", "prohibited",
         "An issuer's director wants the issuer's financial statements to be materially misleading.",
         "How is the director {} treated?",
         "fraudulently misleading the independent public accountant auditing those statements in violation of the Commission's applicable rules",
         "sending a copy of a published annual report to the company library"),
    ),
    (
        ("t15/s7214", "The Board may conduct special inspections", "permitted",
         "The Commission requests a special inspection.",
         "How does the text address {} conducting that inspection?",
         "the Board",
         "the Commission's foreign counterpart acting on its own"),
        ("t15/s7216", "Notwithstanding any other provisions", "permitted",
         "A foreign public accounting firm falls under these production obligations.",
         "What does the passage say about {} allowing the firm to comply through a foreign counterpart?",
         "the Board's staff",
         "the firm's own managers"),
    ),
    (
        ("t15/s7231", "The Board may, on a case", "permitted",
         "An individual exemption from the section 78j–1(g) services prohibition is necessary in the public interest, consistent with investor protection and subject to Commission review as specified.",
         "What is the status of {} granting that exemption in this case?",
         "the Board",
         "a State licensing commission"),
        ("t15/s8231", "Any implied or actual conflict", "required",
         "An amendment to this chapter actually conflicts with the antitrust laws.",
         "What does the text establish about {}?",
         "resolving that conflict in favor of the antitrust laws",
         "holding a public hearing about the conflict"),
    ),
    (
        ("t15/s8203", "After the expiration of the 2-year", "prohibited",
         "The two-year period has expired. No law or regulation provides for State participation in either qualifying database.",
         "What does the text say about the State {}?",
         "collecting a fee for licensing a surplus lines broker",
         "publishing a directory of licensed surplus lines brokers"),
        ("t15/s4505", "The reports required by this chapter", "required",
         "The reports fall under the chapter's reporting requirement.",
         "What does the text say about sending them to {}?",
         "the House Energy and Commerce and Senate Energy and Natural Resources Committees",
         "the governors of every State"),
    ),
    (
        ("t15/s8222", "If the State of domicile of a reinsurer is an NAIC-accredited State or has financial solvency requirements substantially similar to the requirements necessary for NAIC accreditation, no other State", "prohibited",
         "The reinsurer's home State is NAIC-accredited. It does not require the reinsurer to file a supplementary financial schedule.",
         "How is another State {} treated?",
         "requiring the reinsurer to provide that additional financial schedule",
         "publishing a guide to its insurance laws"),
        ("t15/s8223", "A determination of whether an insurer", "required",
         "The issue is whether an insurer qualifies as a reinsurer.",
         "What does the excerpt establish about {}?",
         "making that determination under the laws of the State of domicile in accordance with the paragraph",
         "publishing the determination in a trade journal"),
    ),
    (
        ("t15/s6410", "Nothing in this chapter may be construed", "prohibited",
         "Another propane education and research program is organized and operated under State law.",
         "How does the text address {}?",
         "construing this chapter to supersede that program",
         "conducting a survey of that program's students"),
        ("t15/s6408", "The Council shall inform", "required",
         "The Council's activities have been restricted under the subsection.",
         "What does the text establish about {} informing the Secretary of Energy and Congress of the restriction?",
         "the Council",
         "a propane distributor"),
    ),
    (
        ("t28/s1442a", "A civil or criminal prosecution in a court", "permitted",
         "A US service member faces State prosecution for an act under color of office, before trial or final hearing.",
         "How is {} treated?",
         "removal as prescribed to the federal district where the case is pending",
         "televising the trial"),
        ("t11/s104", "Adjustments made in accordance", "prohibited",
         "The case began before the adjustments under subsection (a).",
         "How does the passage treat {}?",
         "applying the adjustments to that case",
         "informing the parties to that case of the adjustments"),
    ),
    (
        ("t15/s6409", "In all cases", "required",
         "",
         "What does the passage say about using market forces to set the price of {}?",
         "propane",
         "coal"),
        ("t15/s719k", "The State of Alaska is authorized", "permitted",
         "The State of Alaska plans a shipment on the approved transportation system.",
         "What is the status of shipping {} for use within Alaska?",
         "its royalty gas",
         "its nonroyalty gas"),
    ),
)


def _sentence(text, prefix):
    if text.count(prefix) != 1:
        raise ValueError("The source sentence is missing or ambiguous")
    start = text.index(prefix)
    end = text.index(".", start) + 1
    if end != len(text) and text[end] != " ":
        raise ValueError("Unexpected sentence boundary")
    return text[start:end]


def cases(test_path):
    """Return four independently scored questions for each pair of quotations."""
    with Path(test_path).open(encoding="utf-8") as stream:
        corpus = {row["section"]: row["text"] for row in map(json.loads, stream)}
    rows = []
    for number, pair in enumerate(_PAIRS, 1):
        sections = ["/us/usc/" + item[0] for item in pair]
        quotes = [_sentence(corpus[ref], item[1]) for ref, item in zip(sections, pair)]
        passage = " ".join(quotes)
        # Vary source order independently of the matched, unsupported questions.
        for unsupported in (False, True):
            order = (0, 1) if (number >> int(unsupported)) & 1 else (1, 0)
            for i in order:
                _, _, label, facts, question, covered, other = pair[i]
                ask = question.format(other if unsupported else covered)
                rows.append(dict(id=f"usc04-{number:02d}", category="statute",
                                 passage=passage, question=(facts + " " + ask).strip(),
                                 label="unknown" if unsupported else label,
                                 sources=[] if unsupported else [i + 1],
                                 sections=sections.copy(), quotes=quotes.copy()))
    return rows
