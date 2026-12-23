"""Blind, fictional policy contrasts for Satya 0.6.

Each row is a separate reading task. An uncovered act is unknown. Waiving a
duty does not itself license the act. Giving power to delegate does not itself
exercise that power. A holder is the wording of the operative role in the rule,
not the individual filling that role. Source numbers include the necessary facts.
"""
from collections import Counter
from route04 import MARK


def cases(root):
    del root
    rows = []
    p, b, d, u = "permitted", "prohibited", "required", "unknown"

    def quartet(category, slug, rule, ask, variants):
        assert len(variants) == 4
        for extra, question, label, sources, holder in variants:
            passage = " ".join(filter(None, (rule, extra)))
            question = question or ask
            sentences = MARK.split(passage)
            assert all(x.endswith(".") and x.strip() == x for x in sentences)
            assert question.endswith("?") and question.strip() == question
            assert label in (p, b, d, u)
            assert tuple(sorted(set(sources))) == sources
            assert all(1 <= n <= len(sentences) for n in sources)
            assert (label == u) == (not sources) == (not holder)
            if holder:
                assert any(holder in sentences[k-1] for k in sources)
            rows.append(dict(id="fiction06-" + slug, category=category, passage=passage,
                             question=question, label=label, sources=list(sources), holder=holder))

    quartet("identity_status", "kiln",
            "The charcoal buyer must initial the weigh slip. The kiln owner may file a duplicate weigh slip.",
            "What is the status of Keziah initialing the weigh slip?", [
                ("Keziah is the charcoal buyer. Mabon is the kiln owner.", "", d, (1, 3), "The charcoal buyer"),
                ("Mabon is the charcoal buyer. Keziah is the kiln owner.", "", u, (), ""),
                ("Mabon is the charcoal buyer. Keziah is the kiln owner.",
                 "How does the rule treat Keziah filing a duplicate weigh slip?", p, (2, 4), "The kiln owner"),
                ("Keziah met the charcoal buyer. Mabon is the kiln owner.", "", u, (), ""),
            ])
    quartet("identity_status", "atlas",
            "An atlas compiler may name a new inlet. An atlas distributor must not name a new inlet.",
            "What does the policy say about Yarden naming a new inlet?", [
                ("The atlas compiler is Yarden. The atlas distributor is Osric.", "", p, (1, 3), "An atlas compiler"),
                ("The atlas compiler is Osric. The atlas distributor is Yarden.", "", b, (2, 4), "An atlas distributor"),
                ("The atlas compiler is Osric. Yarden has applied to become the atlas distributor.", "", u, (), ""),
                ("The atlas compiler is Osric. The atlas distributor is Yarden.",
                 "How is Osric naming a new inlet treated?", p, (1, 3), "An atlas compiler"),
            ])
    quartet("identity_status", "launchpad",
            "The balloon pilot shall weigh the ballast. The flight sponsor is forbidden to weigh the ballast.",
            "How is Ilona weighing the ballast classified?", [
                ("Ilona is the flight sponsor. Femi is the balloon pilot.", "", b, (2, 3), "The flight sponsor"),
                ("Femi is the flight sponsor. Ilona is the balloon pilot.", "", d, (1, 4), "The balloon pilot"),
                ("Ilona was once the balloon pilot. Femi is the flight sponsor.", "", u, (), ""),
                ("Femi is the flight sponsor. Ilona is the balloon pilot.",
                 "What follows for Femi weighing the ballast?", b, (2, 3), "The flight sponsor"),
            ])
    quartet("identity_status", "trellis",
            "The vineyard steward must mark the rows. Marking the rows is optional for the steward's deputy.",
            "What is the status of Noemi marking the rows?", [
                ("Noemi is the vineyard steward. Jarek is the steward's deputy.", "", d, (1, 3), "The vineyard steward"),
                ("Jarek is the vineyard steward. Noemi is the steward's deputy.", "", p, (2, 4), "the steward's deputy"),
                ("Jarek is the vineyard steward. Noemi works alongside the steward's deputy.", "", u, (), ""),
                ("Noemi is the vineyard steward. Jarek is the steward's deputy.",
                 "How does the text treat Jarek marking the rows?", p, (2, 4), "the steward's deputy"),
            ])

    quartet("actor_recipient", "quay",
            "The harbor master shall send a tide chart to the ferry operator. "
            "The ferry operator may send a tide chart to the harbor master.",
            "How is the harbor master sending a tide chart to the ferry operator treated?", [
                ("", "", d, (1,), "The harbor master"),
                ("", "How is the ferry operator sending a tide chart to the harbor master treated?", p, (2,), "The ferry operator"),
                ("", "How is the ferry operator sending a tide chart to the tug owner treated?", u, (), ""),
                ("", "How is the tug owner sending a tide chart to the ferry operator treated?", u, (), ""),
            ])
    quartet("actor_recipient", "gong",
            "The opening gong must be delivered by the founder to the festival host. "
            "The festival host must not deliver the opening gong to the founder.",
            "What is the status of the founder delivering the opening gong to the festival host?", [
                ("", "", d, (1,), "the founder"),
                ("", "What is the status of the festival host delivering the opening gong to the founder?", b, (2,), "The festival host"),
                ("", "What is the status of the founder delivering the opening gong to a drummer?", u, (), ""),
                ("", "What is the status of a drummer delivering the opening gong to the founder?", u, (), ""),
            ])
    quartet("actor_recipient", "caravan",
            "A drover may lend a pack horse to a scout. A scout shall not lend a pack horse to a drover.",
            "How does the text treat a scout lending a pack horse to a drover?", [
                ("", "", b, (2,), "A scout"),
                ("", "How does the text treat a drover lending a pack horse to a scout?", p, (1,), "A drover"),
                ("", "How does the text treat a drover lending a pack horse to a cook?", u, (), ""),
                ("", "How does the text treat a cook lending a pack horse to a scout?", u, (), ""),
            ])
    quartet("actor_recipient", "bore",
            "After consultation with the geologist, the bore owner may supply core logs to the surveyor. "
            "The bore owner has consulted the geologist.",
            "How is the bore owner supplying core logs to the surveyor treated?", [
                ("", "", p, (1, 2), "the bore owner"),
                ("", "How is the geologist supplying core logs to the surveyor treated?", u, (), ""),
                ("", "How is the surveyor supplying core logs to the bore owner treated?", u, (), ""),
                ("", "How is the bore owner supplying core logs to the geologist treated?", u, (), ""),
            ])

    quartet("delegation", "tent",
            "The ringmaster may appoint a tent inspector. An appointed tent inspector must check the ropes.",
            "What is the status of Neris checking the ropes?", [
                ("The ringmaster appointed Neris as tent inspector.", "", d, (2, 3), "An appointed tent inspector"),
                ("The ringmaster interviewed Neris for the post of tent inspector.", "", u, (), ""),
                ("The ringmaster appointed Pilar as tent inspector. Neris witnessed the appointment.", "", u, (), ""),
                ("", "How is the ringmaster appointing a tent inspector treated?", p, (1,), "The ringmaster"),
            ])
    quartet("delegation", "reed",
            "A reed cutter may authorize an apprentice to bundle reeds. "
            "An apprentice authorized to bundle reeds may do so. "
            "The reed cutter must count the bundles personally.",
            "How is the apprentice bundling reeds treated?", [
                ("The reed cutter authorized this apprentice to bundle reeds.", "", p, (2, 4), "An apprentice authorized to bundle reeds"),
                ("The reed cutter has not yet authorized this apprentice to bundle reeds.", "", u, (), ""),
                ("The reed cutter authorized this apprentice to bundle reeds.",
                 "Whoever else is present, how is the reed cutter counting the bundles personally treated?", d, (3,), "The reed cutter"),
                ("", "How is a reed cutter authorizing an apprentice to bundle reeds treated?", p, (1,), "A reed cutter"),
            ])
    quartet("delegation", "parade",
            "The parade chief shall designate a timekeeper. The designated timekeeper may delay the start. "
            "The parade chief may not delay the start.",
            "What does the charter say about Zubin delaying the start?", [
                ("Zubin is the parade chief. Salome is the designated timekeeper.", "", b, (3, 4), "The parade chief"),
                ("Salome is the parade chief. Zubin is the designated timekeeper.", "", p, (2, 5), "The designated timekeeper"),
                ("Salome is the parade chief. Zubin recommended a timekeeper.", "", u, (), ""),
                ("", "What does the charter say about the parade chief designating a timekeeper?", d, (1,), "The parade chief"),
            ])
    quartet("delegation", "silk",
            "The silk merchant may delegate the inspection to the weaver. "
            "If the merchant delegates the inspection to the weaver, the weaver shall inspect the silk. "
            "The silk merchant must pay the inspection fee in every case.",
            "What is the status of the weaver inspecting the silk?", [
                ("The merchant delegated the inspection to the weaver.", "", d, (2, 4), "the weaver"),
                ("The merchant discussed delegating the inspection to the weaver.", "", u, (), ""),
                ("The merchant delegated the inspection to the weaver.",
                 "How does the rule treat the weaver paying the inspection fee?", u, (), ""),
                ("The merchant delegated the inspection to the weaver.",
                 "How does the rule treat the silk merchant paying the inspection fee?", d, (3,), "The silk merchant"),
            ])

    quartet("negation_scope", "dye",
            "The dyer need not stir the vat. The dyer must not drain the vat. The dyer may cover the vat.",
            "How is the dyer stirring the vat treated?", [
                ("", "", u, (), ""),
                ("", "How is the dyer draining the vat treated?", b, (2,), "The dyer"),
                ("", "How is the dyer covering the vat treated?", p, (3,), "The dyer"),
                ("", "How is an apprentice draining the vat treated?", u, (), ""),
            ])
    quartet("negation_scope", "spindle", "",
            "What does the notice say about the machinist oiling the spindle?", [
                ("The machinist is not required to oil the spindle.", "", u, (), ""),
                ("The machinist is required not to oil the spindle.", "", b, (1,), "The machinist"),
                ("The machinist may oil the spindle but is not required to do so.", "", p, (1,), "The machinist"),
                ("The machinist is required to oil the spindle.", "", d, (1,), "The machinist"),
            ])
    quartet("negation_scope", "telegraph",
            "The telegraph operator may copy the message but must not copy the cipher key. "
            "The code clerk shall copy the cipher key.",
            "How does the rule classify the telegraph operator copying the message?", [
                ("", "", p, (1,), "The telegraph operator"),
                ("", "How does the rule classify the telegraph operator copying the cipher key?", b, (1,), "The telegraph operator"),
                ("", "How does the rule classify the code clerk copying the cipher key?", d, (2,), "The code clerk"),
                ("", "How does the rule classify the code clerk copying the message?", u, (), ""),
            ])
    quartet("negation_scope", "chapel", "",
            "What is the status of a bell ringer sounding the chime?", [
                ("No bell ringer is obliged to sound the chime.", "", u, (), ""),
                ("No bell ringer may sound the chime.", "", b, (1,), "bell ringer"),
                ("Every bell ringer shall sound the chime.", "", d, (1,), "Every bell ringer"),
                ("A bell ringer may sound the chime at will.", "", p, (1,), "A bell ringer"),
            ])

    quartet("condition_and", "turntable",
            "The rail mechanic must rotate the turntable if the brake is released and the platform is empty.",
            "What does the instruction say about the rail mechanic rotating the turntable?", [
                ("The brake is released. The platform is empty.", "", d, (1, 2, 3), "The rail mechanic"),
                ("The brake is released. The platform is occupied.", "", u, (), ""),
                ("The platform is empty. The brake has not been checked.", "", u, (), ""),
                ("The platform is empty. The brake is released. The track is wet.", "", d, (1, 2, 3), "The rail mechanic"),
            ])
    quartet("condition_and", "cask",
            "A cooper may ship a cask if it has passed both the leak test and the pressure test.",
            "How is a cooper shipping cask twelve treated?", [
                ("Cask twelve passed the leak test. Cask twelve passed the pressure test.", "", p, (1, 2, 3), "A cooper"),
                ("Cask twelve passed the leak test. Cask thirteen passed the pressure test.", "", u, (), ""),
                ("Cask thirteen passed the leak test. Cask twelve passed the pressure test.", "", u, (), ""),
                ("Cask twelve passed the leak test. Cask thirteen failed the pressure test. Cask twelve passed the pressure test.", "", p, (1, 2, 4), "A cooper"),
            ])
    quartet("condition_and", "cloister",
            "The archivist must not unroll the scroll when the room is damp and the fan is off.",
            "What is the status of the archivist unrolling the scroll?", [
                ("The room is damp. The fan is off.", "", b, (1, 2, 3), "The archivist"),
                ("The room is dry. The fan is off.", "", u, (), ""),
                ("The room is damp. The fan is on.", "", u, (), ""),
                ("The fan is off. The room is damp. The door is open.", "", b, (1, 2, 3), "The archivist"),
            ])
    quartet("condition_and", "secretariat",
            "The polling secretary shall reopen the count if both tellers object. "
            "The two tellers are Kerensa and Eloy.",
            "How is the polling secretary reopening the count classified?", [
                ("Kerensa objects. Eloy objects.", "", d, (1, 2, 3, 4), "The polling secretary"),
                ("Kerensa objects. Eloy abstains.", "", u, (), ""),
                ("Kerensa objects. Briony objects.", "", u, (), ""),
                ("Briony objects. Eloy objects. Kerensa objects.", "", d, (1, 2, 4, 5), "The polling secretary"),
            ])

    quartet("condition_or", "dune",
            "The ranger shall close the dune path if the sand shifts or the fence falls.",
            "How does the rule treat the ranger closing the dune path?", [
                ("The sand shifts. The fence is upright.", "", d, (1, 2), "The ranger"),
                ("The sand is stable. The fence falls.", "", d, (1, 3), "The ranger"),
                ("The sand is stable. The fence is upright.", "", u, (), ""),
                ("The sand is stable. A nearby tree falls.", "", u, (), ""),
            ])
    quartet("condition_or", "skylight",
            "If either the glass is cracked or the latch is loose, a roofer may replace the skylight.",
            "What is the status of a roofer replacing the skylight?", [
                ("The glass is cracked. The latch is tight.", "", p, (1, 2), "a roofer"),
                ("The glass is intact. The latch is loose.", "", p, (1, 3), "a roofer"),
                ("The glass is intact. The latch is tight.", "", u, (), ""),
                ("The gutter is loose. The glass is intact.", "", u, (), ""),
            ])
    quartet("condition_or", "waterwheel",
            "The miller shall not run the waterwheel if either axle is bent. "
            "The only axles are the front axle and the rear axle.",
            "How is the miller running the waterwheel treated?", [
                ("The front axle is bent. The rear axle is straight.", "", b, (1, 2, 3), "The miller"),
                ("The front axle is straight. The rear axle is bent.", "", b, (1, 2, 4), "The miller"),
                ("The front axle is straight. The rear axle is straight.", "", u, (), ""),
                ("The front axle is straight. The rear axle has not been inspected.", "", u, (), ""),
            ])
    quartet("condition_or", "origami",
            "A contestant may enter the folding contest if the contestant has a red ribbon or a silver medal.",
            "How is Briony entering the folding contest treated?", [
                ("Briony is a contestant. Briony has a silver medal. Iven has a red ribbon.", "", p, (1, 2, 3), "A contestant"),
                ("Briony is a contestant. Briony has a red ribbon. Iven has a silver medal.", "", p, (1, 2, 3), "A contestant"),
                ("Briony is a contestant. Iven has a red ribbon. Iven has a silver medal.", "", u, (), ""),
                ("Briony is a contestant. Briony has a silver ribbon. Iven has a red medal.", "", u, (), ""),
            ])

    quartet("exception", "skiff",
            "Except for rescue skiffs, skiffs must carry a spare oar.",
            "What is the status of this skiff carrying a spare oar?", [
                ("This skiff is a rescue skiff.", "", u, (), ""),
                ("This skiff is not a rescue skiff.", "", d, (1, 2), "skiffs"),
                ("This skiff is a rescue skiff. Rescue skiffs may carry a spare oar.", "", p, (2, 3), "Rescue skiffs"),
                ("This skiff is a rescue skiff. Rescue skiffs may not carry a spare oar.", "", b, (2, 3), "Rescue skiffs"),
            ])
    quartet("exception", "pavilion",
            "Dancers may wear boots except on the sprung floor. On the sprung floor, dancers shall not wear boots.",
            "How is a dancer wearing boots here treated?", [
                ("This is the sprung floor.", "", b, (2, 3), "dancers"),
                ("This is not the sprung floor.", "", p, (1, 3), "Dancers"),
                ("Nobody has identified the floor here.", "", u, (), ""),
                ("The sprung floor is upstairs. The dancer's location is unknown.", "", u, (), ""),
            ])
    quartet("exception", "auction",
            "A bidder may not inspect the reserve price unless the auctioneer has published it.",
            "What is the status of a bidder inspecting the reserve price?", [
                ("The auctioneer has not published the reserve price.", "", b, (1, 2), "A bidder"),
                ("The auctioneer has published the reserve price.", "", u, (), ""),
                ("A bidder has published the reserve price.", "", u, (), ""),
                ("The auctioneer has published the reserve price. Bidders may inspect a reserve price published by the auctioneer.", "", p, (2, 3), "Bidders"),
            ])
    quartet("exception", "chess",
            "Every chess player other than the defending champion must enter a qualifying round. "
            "The defending champion may enter a qualifying round.",
            "How does the rule treat Edda entering a qualifying round?", [
                ("Edda is the defending champion.", "", p, (2, 3), "The defending champion"),
                ("Edda is a chess player. Edda is not the defending champion.", "", d, (1, 3, 4), "Every chess player other than the defending champion"),
                ("Edda is a chess player. The identity of the defending champion is unknown.", "", u, (), ""),
                ("Edda coaches the defending champion.", "", u, (), ""),
            ])

    quartet("attribute_binding", "bronze",
            "A foundry may melt an ingot with a circular stamp. A foundry must not melt an ingot with a square stamp.",
            "How is the foundry melting ingot six treated?", [
                ("Ingot six has a circular stamp. Ingot four has a square stamp.", "", p, (1, 3), "A foundry"),
                ("Ingot four has a circular stamp. Ingot six has a square stamp.", "", b, (2, 4), "A foundry"),
                ("Ingot six has a circular base. Ingot four has a square stamp.", "", u, (), ""),
                ("Ingot six has a square base. Ingot four has a circular stamp.", "", u, (), ""),
            ])
    quartet("attribute_binding", "harness",
            "A groom must retire a harness if its buckle is split. A groom may reuse a harness if its buckle is sound.",
            "What does the handbook say about the groom retiring harness three?", [
                ("Harness three has a split buckle. Harness five has a sound buckle.", "", d, (1, 3), "A groom"),
                ("Harness three has a split strap. Harness five has a split buckle.", "", u, (), ""),
                ("Harness three has a split buckle. Harness five has a sound buckle.",
                 "What does the handbook say about the groom reusing harness five?", p, (2, 4), "A groom"),
                ("Harness three has a sound strap. Harness five has a sound buckle.",
                 "What does the handbook say about the groom reusing harness three?", u, (), ""),
            ])
    quartet("attribute_binding", "mosaic",
            "The tile setter may trim a tile with a rough edge. The tile setter must not trim a tile with a glazed edge.",
            "What does the contract say about the tile setter trimming tile two?", [
                ("Tile two has a glazed edge. Tile one has a rough edge.", "", b, (2, 3), "The tile setter"),
                ("Tile one has a glazed edge. Tile two has a rough edge.", "", p, (1, 4), "The tile setter"),
                ("Tile two has a glazed center. Tile one has a rough edge.", "", u, (), ""),
                ("Tile two has a rough center. Tile one has a glazed edge.", "", u, (), ""),
            ])
    quartet("attribute_binding", "willow",
            "A groundskeeper must prune a willow with a broken branch. A groundskeeper must not prune a willow with a nesting bird.",
            "How does the instruction treat the groundskeeper pruning the east willow?", [
                ("The east willow has a broken branch. The west willow has a nesting bird.", "", d, (1, 3), "A groundskeeper"),
                ("The west willow has a broken branch. The east willow has a nesting bird.", "", b, (2, 4), "A groundskeeper"),
                ("The east willow has a bird feeder. The west willow has a nesting bird.", "", u, (), ""),
                ("The east willow has a broken bird feeder. The west willow has a broken branch.", "", u, (), ""),
            ])

    assert len(rows) == len({(r["passage"], r["question"]) for r in rows}) == 128
    assert Counter(r["category"] for r in rows).most_common()[-1][1] == 16
    assert len({r["id"] for r in rows}) == 32
    return rows
