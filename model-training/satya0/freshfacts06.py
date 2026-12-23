"""Independent fictional policy questions. No outside facts are assumed.

Each group has a fixed question. Changes concern the passage alone.
The holder is the exact expression for the actor in the applicable rule.
Unknown means no disposition for this action follows from this passage.
"""
from collections import Counter
from route04 import MARK


def cases(root):
    del root
    rows = []
    yes, no, duty, gap = "permitted", "prohibited", "required", "unknown"

    def group(category, slug, policy, question, variants):
        assert len(variants) == 4 and question.endswith("?")
        assert gap in {v[1] for v in variants} and len({v[1] for v in variants}) >= 2
        for facts, label, support, holder in variants:
            passage = " ".join((policy, facts))
            parts = MARK.split(passage)
            assert all(s.endswith(".") and s.strip() == s for s in parts)
            assert tuple(sorted(set(support))) == support
            assert all(1 <= i <= len(parts) for i in support)
            assert label in (yes, no, duty, gap)
            assert (label == gap) == (not support) == (not holder)
            if holder:
                assert holder in parts[support[0] - 1]
            rows.append(dict(id="fresh06-" + slug, category=category, passage=passage,
                             question=question, label=label, sources=list(support), holder=holder))

    group("actor", "marimba",
          "The conductor may retune the marimba. The soloist must not retune it.",
          "What does the program say about Halima retuning the marimba?", [
              ("Halima is the soloist. Jory is the conductor.", no, (2, 3), "The soloist"),
              ("Jory is the soloist. Halima is the conductor.", yes, (1, 4), "The conductor"),
              ("Jory is the soloist. Halima hired the conductor.", gap, (), ""),
              ("Halima hired the soloist. Jory is the conductor.", gap, (), ""),
          ])
    group("actor", "ink",
          "The printer must refill the ink pot before the run. The illustrator may inspect the ink pot before the run.",
          "How is Edda refilling the ink pot before the run treated?", [
              ("Edda serves as the illustrator and Tycho serves as the printer.", gap, (), ""),
              ("Tycho serves as the illustrator and Edda serves as the printer.", duty, (1, 3), "The printer"),
              ("The printer is Tycho's sister Edda.", duty, (1, 3), "The printer"),
              ("The printer is Edda's brother Tycho.", gap, (), ""),
          ])
    group("actor", "falcon",
          "A falcon may be weighed by its handler. A spectator is forbidden to weigh the falcon.",
          "How do the instructions classify Zuleika weighing this falcon?", [
              ("Nicanor is the handler of this falcon. Zuleika is a spectator.", no, (2, 4), "A spectator"),
              ("Zuleika is the handler of this falcon. Nicanor is a spectator.", yes, (1, 3), "its handler"),
              ("Zuleika trained the handler of this falcon. Nicanor is a spectator.", gap, (), ""),
              ("Nicanor is the handler of this falcon. Zuleika is a handler of another falcon.", gap, (), ""),
          ])
    group("actor", "snow",
          "The snow sculptor must sign the carving. The judge must sign the score sheet.",
          "What is the status of Orietta signing the score sheet?", [
              ("Orietta, the snow sculptor, introduced Llew, the judge.", gap, (), ""),
              ("Orietta, the judge, introduced Llew, the snow sculptor.", duty, (2, 3), "The judge"),
              ("Llew, the snow sculptor, introduced Orietta, the judge.", duty, (2, 3), "The judge"),
              ("Llew, the judge, introduced Orietta, the snow sculptor.", gap, (), ""),
          ])

    group("recipient", "sample",
          "The perfumer may send a sample to the buyer. The perfumer must not send a sample to the critic.",
          "How does the rule treat the perfumer sending a sample to Clovis?", [
              ("The buyer is Clovis. The critic is Vesta.", yes, (1, 3), "The perfumer"),
              ("The buyer is Vesta. The critic is Clovis.", no, (2, 4), "The perfumer"),
              ("The buyer employs Clovis. The critic is Vesta.", gap, (), ""),
              ("The buyer is Vesta. The critic employs Clovis.", gap, (), ""),
          ])
    group("recipient", "plan",
          "The surveyor must deliver a floor plan to the leaseholder. The surveyor must deliver a receipt to the caretaker.",
          "What applies to the surveyor delivering a floor plan to Nazim?", [
              ("Nazim is the caretaker and Delia is the leaseholder.", gap, (), ""),
              ("Delia is the caretaker and Nazim is the leaseholder.", duty, (1, 3), "The surveyor"),
              ("Delia is the caretaker of the property leased to Nazim, its leaseholder.", duty, (1, 3), "The surveyor"),
              ("Nazim is the caretaker of the property leased to Delia, its leaseholder.", gap, (), ""),
          ])
    group("recipient", "purse",
          "The treasurer must award the purse to the winner. The treasurer may give a ribbon to the runner-up.",
          "What follows about the treasurer awarding the purse to Liora?", [
              ("The winner was Liora and the runner-up was Osric.", duty, (1, 3), "The treasurer"),
              ("The winner was Osric and the runner-up was Liora.", gap, (), ""),
              ("The winner Osric was coached by Liora.", gap, (), ""),
              ("The winner Liora was coached by Osric.", duty, (1, 3), "The treasurer"),
          ])
    group("recipient", "lens",
          "The optician must not pass a trial lens to an observer. The optician may pass a trial lens to the examiner.",
          "How is passing a trial lens from the optician to Ivor treated?", [
              ("The examiner asked Ivor to fetch an observer.", gap, (), ""),
              ("Ivor is the examiner who asked for an observer.", yes, (2, 3), "The optician"),
              ("Ivor is an observer who asked for the examiner.", no, (1, 3), "The optician"),
              ("An observer asked Ivor to fetch the examiner.", gap, (), ""),
          ])

    group("condition", "bassoon",
          "If the joint is dry and the cork is intact, the musician may assemble the bassoon.",
          "What applies to the musician assembling the bassoon?", [
              ("The cork is intact. The joint is wet.", gap, (), ""),
              ("The joint is dry. The cork is intact.", yes, (1, 2, 3), "the musician"),
              ("The joint is dry. The cork is missing.", gap, (), ""),
              ("The cork is intact. The joint has been inspected.", gap, (), ""),
          ])
    group("condition", "pier",
          "The dockmaster must close the pier if fog settles or the tide reaches the marker.",
          "How does the notice treat the dockmaster closing the pier?", [
              ("No fog has settled. The tide has reached the marker.", duty, (1, 3), "The dockmaster"),
              ("No fog has settled. The tide has not reached the marker.", gap, (), ""),
              ("Fog has settled. The tide has not reached the marker.", duty, (1, 2), "The dockmaster"),
              ("A fog forecast was issued. The marker was repainted.", gap, (), ""),
          ])
    group("condition", "tunnel",
          "When the tunnel is occupied, a marshal must not raise the gate. When the tunnel is empty, a marshal may raise the gate.",
          "What is the status of a marshal raising the gate?", [
              ("The tunnel is empty. The platform is occupied.", yes, (2, 3), "a marshal"),
              ("The tunnel is occupied. The platform is empty.", no, (1, 3), "a marshal"),
              ("The tunnel has been inspected. The platform is empty.", gap, (), ""),
              ("The platform is occupied. The tunnel will be inspected tomorrow.", gap, (), ""),
          ])
    group("condition", "cistern",
          "The plumber must drain the cistern unless the owner has granted a waiver.",
          "What does the instruction say about the plumber draining the cistern?", [
              ("The owner has been asked for a waiver.", gap, (), ""),
              ("The owner has not granted a waiver.", duty, (1, 2), "The plumber"),
              ("The owner has granted a waiver.", gap, (), ""),
              ("No waiver has been granted by anyone.", duty, (1, 2), "The plumber"),
          ])

    group("exception", "forge",
          "All smiths except visiting smiths must attend the briefing. Visiting smiths may attend the briefing.",
          "What applies to this smith attending the briefing?", [
              ("This smith is a visiting smith.", yes, (2, 3), "Visiting smiths"),
              ("This smith is not a visiting smith.", duty, (1, 3), "All smiths"),
              ("This smith introduced a visiting smith.", gap, (), ""),
              ("This smith received the briefing schedule.", gap, (), ""),
          ])
    group("exception", "posters",
          "A promoter must not put up posters anywhere except on the notice board. A promoter may put up posters on the notice board.",
          "How is the promoter putting up posters on this surface treated?", [
              ("This surface is the notice board.", yes, (2, 3), "A promoter"),
              ("This surface is not the notice board.", no, (1, 3), "A promoter"),
              ("This surface is made of pine. The notice board is made of pine.", gap, (), ""),
              ("This surface was measured yesterday.", gap, (), ""),
          ])
    group("exception", "tallow",
          "Except during a power cut, the chandler must use the electric scale. During a power cut, the chandler must use the beam scale.",
          "What does the policy say about the chandler using the electric scale now?", [
              ("A power cut is in progress.", gap, (), ""),
              ("There is no power cut now.", duty, (1, 3), "the chandler"),
              ("The power company sent a notice.", gap, (), ""),
              ("The power cut has ended and power is on.", duty, (1, 3), "the chandler"),
          ])
    group("exception", "ballet",
          "Except in the final rehearsal, dancers must wear soft shoes. In the final rehearsal, dancers are forbidden to wear soft shoes.",
          "How is a dancer wearing soft shoes at this rehearsal treated?", [
              ("This rehearsal is not the final rehearsal.", duty, (1, 3), "dancers"),
              ("This rehearsal is the final rehearsal.", no, (2, 3), "dancers"),
              ("The final rehearsal starts at noon. This rehearsal takes place on Tuesday.", gap, (), ""),
              ("The final rehearsal is in the city. This rehearsal is in the city.", gap, (), ""),
          ])

    group("property", "parasol",
          "A merchant may sell a parasol with a bamboo handle. A merchant must not sell a parasol with a cracked handle.",
          "What applies to a merchant selling the striped parasol?", [
              ("The striped parasol has a bamboo handle. The plain parasol has a cracked rib.", yes, (1, 3), "A merchant"),
              ("The striped parasol has a bamboo rib. The plain parasol has a cracked handle.", gap, (), ""),
              ("The plain parasol has a bamboo rib. The striped parasol has a cracked handle.", no, (2, 4), "A merchant"),
              ("The plain parasol has a bamboo handle. The striped parasol has a cracked rib.", gap, (), ""),
          ])
    group("property", "notebook",
          "A bookbinder must repair a notebook with a torn spine. A bookbinder may repair a notebook with a faded spine.",
          "How does the rule treat the bookbinder repairing notebook K?", [
              ("Notebook J has a torn spine. Notebook K has a faded cover.", gap, (), ""),
              ("Notebook K has a torn spine. Notebook J has a faded cover.", duty, (1, 3), "A bookbinder"),
              ("Notebook J has a torn cover. Notebook K has a faded spine.", yes, (2, 4), "A bookbinder"),
              ("Notebook K has a torn cover. Notebook J has a faded spine.", gap, (), ""),
          ])
    group("property", "trout",
          "The inspector must reject trout from an unlicensed farm. The inspector may accept trout from a licensed farm.",
          "What is the status of the inspector rejecting the trout from Moss Farm?", [
              ("Moss Farm is licensed. Brook Farm is unlicensed.", gap, (), ""),
              ("Brook Farm is licensed. Moss Farm is unlicensed.", duty, (1, 3), "The inspector"),
              ("The truck from Moss Farm is unlicensed. Brook Farm is licensed.", gap, (), ""),
              ("The truck from Brook Farm is licensed. Moss Farm is unlicensed.", duty, (1, 3), "The inspector"),
          ])
    group("property", "sundial",
          "A conservator must not move a sundial with a loose base. A conservator may move a sundial with a secure base.",
          "What follows about the conservator moving the northern sundial?", [
              ("The southern sundial has a loose base. The northern sundial has a secure pointer.", gap, (), ""),
              ("The northern sundial has a loose base. The southern sundial has a secure pointer.", no, (1, 3), "A conservator"),
              ("The southern sundial has a loose pointer. The northern sundial has a secure base.", yes, (2, 4), "A conservator"),
              ("The northern sundial has a loose pointer. The southern sundial has a secure base.", gap, (), ""),
          ])

    assert len(rows) == len({(r["passage"], r["question"]) for r in rows}) == 80
    assert len({r["id"] for r in rows}) == 20
    assert set(Counter(r["category"] for r in rows).values()) == {16}
    return rows
