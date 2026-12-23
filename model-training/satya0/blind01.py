"""Independent, hand-written pairs of fictional rules for evaluation only.

The two questions in each pair differ at a single marked span. No outside
rules or default assumptions apply. An optional act is permitted, a duty is
required, a ban is prohibited, and an unresolved status is unknown.
"""


_PAIRS = {
    "modality": (
        (
            "badge",
            "The pool handbook says guests {} wear a visitor badge in the water. "
            "Lin is a guest. What is the status of Lin wearing the badge in the water?",
            ("may", "may not"),
            ("permitted", "prohibited"),
        ),
        (
            "lamp",
            "Each operator receives a lamp. Taking it home {} under the workshop rules. "
            "How do those rules treat an operator taking the lamp home?",
            ("is forbidden", "is a matter of personal choice"),
            ("prohibited", "permitted"),
        ),
        (
            "worksheet",
            "The course guide describes submitting a weekly worksheet as {} for all students. "
            "Sam is enrolled. What is the status of Sam submitting the worksheet?",
            ("optional", "compulsory"),
            ("permitted", "required"),
        ),
        (
            "deck",
            "The captain tells the crew that inspecting the deck before sailing {}. "
            "What is the crew's obligation regarding the inspection?",
            ("is their duty", "is up to them"),
            ("required", "permitted"),
        ),
        (
            "address",
            "Under the competition rules a contestant must {} include a home address on the entry. "
            "How do the rules treat including that address?",
            ("always", "never"),
            ("required", "prohibited"),
        ),
        (
            "minutes",
            "The guild {} its officers to keep a record of each vote. "
            "What is the status of an officer keeping such a record?",
            ("forbids", "requires"),
            ("prohibited", "required"),
        ),
        (
            "dues",
            "Members can pay online. Paying in cash is {} at the club counter. "
            "What is the status of a member paying cash at that counter?",
            ("also an option", "strictly barred"),
            ("permitted", "prohibited"),
        ),
        (
            "drawing",
            "The exhibition terms {} copying a drawing by hand. "
            "How do those terms apply to a visitor making a hand copy?",
            ("rule out", "expressly allow"),
            ("prohibited", "permitted"),
        ),
        (
            "index",
            "For every new volume the librarian {} prepare an index. "
            "A new volume arrived today. How do the rules treat preparing its index?",
            ("is free to", "has a duty to"),
            ("permitted", "required"),
        ),
        (
            "caption",
            "A caption {} accompany each photograph, according to the editor. "
            "What is the status of sending a caption with a photograph?",
            ("shall", "may"),
            ("required", "permitted"),
        ),
        (
            "exit",
            "The hall rule {} leaving the side exit unlocked during a show. "
            "A show is in progress. What is the status of leaving that exit unlocked?",
            ("mandates", "forbids"),
            ("required", "prohibited"),
        ),
        (
            "sample",
            "The testing manual says to {} seal every sample before storage. "
            "How does it treat sealing a sample before storage?",
            ("never", "always"),
            ("prohibited", "required"),
        ),
    ),
    "exception": (
        (
            "greenhouse",
            "Visitors may enter the greenhouse except during spraying, when entry is barred. "
            "Spraying {}. What is the status of a visitor entering now?",
            ("ended an hour ago", "is still under way"),
            ("permitted", "prohibited"),
        ),
        (
            "backstage",
            "Nobody may go backstage except staff, who may do so at their discretion. "
            "The usher {} on the staff list. How do the rules treat the usher going backstage?",
            ("is not", "is"),
            ("prohibited", "permitted"),
        ),
        (
            "notice",
            "Posting a notice is optional, except that branches near the river must post one. "
            "This branch is {} the river. What is the status of posting a notice here?",
            ("far from", "near"),
            ("permitted", "required"),
        ),
        (
            "inventory",
            "Each store has to count stock on Friday. A store closed all week can choose whether "
            "to count it. This store {}. What is the status of its Friday stock count?",
            ("opened on Tuesday", "was closed all week"),
            ("required", "permitted"),
        ),
        (
            "roll",
            "Every name must appear on the public roll except names under seal, which must stay off it. "
            "This name {} under seal. What is the status of putting it on the roll?",
            ("is not", "is"),
            ("required", "prohibited"),
        ),
        (
            "gate",
            "Guards must not open the yard gate unless the alarm sounds. On hearing the alarm they "
            "must open it. The guard {}. What is the status of opening the gate now?",
            ("hears no alarm", "hears the alarm"),
            ("prohibited", "required"),
        ),
        (
            "loan",
            "Books may be borrowed for a week. The only exception is the map collection, "
            "which cannot be borrowed. This book belongs to the {} collection. "
            "How does the rule treat borrowing it for a week?",
            ("history", "map"),
            ("permitted", "prohibited"),
        ),
        (
            "sketch",
            "The ban on making images has one exception. A guest can make a pencil sketch if desired. "
            "The guest plans to make {}. How does the rule treat this plan?",
            ("an oil painting", "a pencil sketch"),
            ("prohibited", "permitted"),
        ),
        (
            "cover",
            "Wearing a cover is compulsory in the factory. In the office alone, workers can wear one "
            "by choice. A worker is in the {}. What is the status of wearing a cover there?",
            ("office", "factory"),
            ("permitted", "required"),
        ),
        (
            "departure",
            "All departures must be announced. For a private flight the dispatcher may decide "
            "whether to announce it. This is a {} flight. How is announcing this departure treated?",
            ("public", "private"),
            ("required", "permitted"),
        ),
        (
            "mail",
            "The clerk is to open each envelope on arrival. This instruction gives way to a ban "
            "on opening envelopes marked personal. The envelope {}. What is the status of opening it?",
            ("has no marking", "is marked personal"),
            ("required", "prohibited"),
        ),
        (
            "siren",
            "A siren must sound at noon. This is overridden on quiet days, when sounding it is forbidden. "
            "Today {} a quiet day. What is the status of sounding the siren at noon?",
            ("is", "is not"),
            ("prohibited", "required"),
        ),
    ),
    "evidence": (
        (
            "receipt",
            "A return is optional with a signed receipt and barred without one. "
            "The register confirms the customer {} a signed receipt. What is the status of making the return?",
            ("has", "lacks"),
            ("permitted", "prohibited"),
        ),
        (
            "clock",
            "Anyone may leave a parcel up to and including noon. Later deposits are forbidden. "
            "The desk clock reads {}. What is the status of leaving a parcel now?",
            ("one minute past noon", "noon exactly"),
            ("prohibited", "permitted"),
        ),
        (
            "weight",
            "A load weighing at least ten tons must be weighed twice. A lighter load may be weighed "
            "twice by choice. The scale shows {} tons. What is the status of a second weighing?",
            ("nine", "ten"),
            ("permitted", "required"),
        ),
        (
            "attendance",
            "Attendance at rehearsal is compulsory for the lead and voluntary for the understudy. "
            "The cast list assigns Jo the role of {}. What is the status of Jo attending rehearsal?",
            ("lead", "understudy"),
            ("required", "permitted"),
        ),
        (
            "signal",
            "A blue signal means the driver has to cross. A red signal means crossing is banned. "
            "The camera shows a {} signal. How should crossing be classified?",
            ("blue", "red"),
            ("required", "prohibited"),
        ),
        (
            "ballot",
            "A ballot bearing both seals must be counted. All other ballots must be discarded without "
            "being counted. Inspection reveals {}. What is the status of counting this ballot?",
            ("just one seal", "both seals"),
            ("prohibited", "required"),
        ),
        (
            "key",
            "Either a brass key or a silver key gives the bearer a choice to enter the shed. "
            "Anyone with neither is barred. Kim carries {}. How is Kim's entry treated?",
            ("only a silver key", "no key"),
            ("permitted", "prohibited"),
        ),
        (
            "floor",
            "Members may vote if more than twenty voters are present. With twenty or fewer, no one may vote. "
            "The final count is {} voters. What is the status of a member voting?",
            ("twenty", "twenty-one"),
            ("prohibited", "permitted"),
        ),
        (
            "repair",
            "The garage must issue a report if a fault is found. Otherwise it is free to issue one or not. "
            "The inspection found {}. What is the status of issuing a report?",
            ("no fault", "a fault"),
            ("permitted", "required"),
        ),
        (
            "copy",
            "The board must obtain a copy when an order is both signed and dated. In all other cases "
            "it may obtain a copy if it wishes. This signed order {}. How is obtaining a copy treated?",
            ("bears a date", "is undated"),
            ("required", "permitted"),
        ),
        (
            "shipment",
            "If the morning test passes, dispatch is compulsory. If it fails, dispatch is barred. "
            "A corrected report replaces the earlier one. The corrected report records {}. "
            "What is the status of dispatch?",
            ("a pass", "a failure"),
            ("required", "prohibited"),
        ),
        (
            "ship",
            "The port bans unloading before the inspection ends and orders unloading immediately "
            "when it ends. The inspector reports that the inspection {}. How is unloading now treated?",
            ("is still in progress", "has just ended"),
            ("prohibited", "required"),
        ),
    ),
    "unknown": (
        (
            "permit",
            "Anyone with a valid pass may enter the field. Entry is banned for everyone else. "
            "The scan {}. How do the rules treat the visitor entering?",
            ("shows a valid pass", "shows only the visitor's name"),
            ("permitted", "unknown"),
        ),
        (
            "row",
            "Anyone may choose a seat in rows one through four. Sitting farther back is forbidden. "
            "The ticket shows {}. What is the status of sitting in the assigned seat?",
            ("the seat number but no row", "row three"),
            ("unknown", "permitted"),
        ),
        (
            "renewal",
            "Renewal is optional for an account paid in full and barred for any other account. "
            "Two equally reliable records {}. Neither overrides the other. How is renewal treated?",
            ("both show payment in full", "disagree on whether payment was complete"),
            ("permitted", "unknown"),
        ),
        (
            "stamps",
            "One current stamp is enough for a visitor to have the option of entry. Without one, "
            "entry is barred. One stamp is unreadable. A second stamp is {}. How is entry treated?",
            ("also unreadable", "current"),
            ("unknown", "permitted"),
        ),
        (
            "platform",
            "An adult may stand on the platform. A child may not. The only record about Pat "
            "states that Pat is {}. What is the status of Pat standing on the platform?",
            ("an adult", "a local resident"),
            ("permitted", "unknown"),
        ),
        (
            "trial",
            "A trial member can choose to attend the meeting. Visitors may not attend. "
            "The roster lists Mira as {}. How does the attendance rule apply to Mira?",
            ("either a visitor or a trial member", "a trial member"),
            ("unknown", "permitted"),
        ),
        (
            "revision",
            "The old rule lets guests swim if they wish. Its replacement bans guest swimming. "
            "The switch between rules occurs {}. What is the status of a guest swimming today?",
            ("tomorrow", "on a date missing from the file"),
            ("permitted", "unknown"),
        ),
        (
            "conflict",
            "One rule allows any guest to make a recording by choice. Another bans all guest recordings. "
            "{} How should a guest recording the session be classified?",
            ("Both apply equally and there is no priority rule.", "The rule allowing recordings takes priority."),
            ("unknown", "permitted"),
        ),
        (
            "lease",
            "Subletting is optional with the owner's consent and banned without it. "
            "The owner has {}. What is the status of subletting?",
            ("expressly refused consent", "given a reply that is missing from the file"),
            ("prohibited", "unknown"),
        ),
        (
            "dusk",
            "Fishing is open to everyone before sunset and forbidden from sunset onward. "
            "The log places the event {}. What is the status of fishing then?",
            ("at an unspecified time that day", "after sunset"),
            ("unknown", "prohibited"),
        ),
        (
            "seal",
            "A crate can be opened by choice only if its seal is intact and the label is green. "
            "Otherwise opening it is forbidden. The seal was not checked. The label {}. "
            "What is the status of opening this crate?",
            ("is red", "is green"),
            ("prohibited", "unknown"),
        ),
        (
            "age",
            "Riders aged sixteen or older can ride alone by choice. Younger riders may not ride alone. "
            "The only age information places the rider {}. How is riding alone treated?",
            ("between fourteen and eighteen", "below sixteen"),
            ("unknown", "prohibited"),
        ),
        (
            "sign",
            "A red sign bars entry. A white sign allows entry at one's discretion. "
            "Two witnesses of equal standing {}. There is no other evidence. How is entry treated?",
            ("agree the sign was red", "report different colors, red and white"),
            ("prohibited", "unknown"),
        ),
        (
            "rank",
            "The general policy lets members publish their notes. The committee policy bans that same act. "
            "Both policies apply. {} How is a member publishing notes treated?",
            ("Nothing settles which policy wins.", "The committee policy controls when the two disagree."),
            ("unknown", "prohibited"),
        ),
        (
            "mailbox",
            "A locked mailbox must not be moved. Moving an unlocked mailbox is optional. "
            "The report says the mailbox was {}. What is the status of moving it?",
            ("locked", "painted blue, without describing the lock"),
            ("prohibited", "unknown"),
        ),
        (
            "trip",
            "Taking the trip is optional for staff and barred for visitors. "
            "A first report describes the traveler as a visitor. A second calls the traveler a staff member. "
            "{} What is the status of taking the trip?",
            ("Both reports have equal weight.", "The second report was withdrawn."),
            ("unknown", "prohibited"),
        ),
        (
            "slot",
            "An occupied slot must be reported. Reporting an empty slot is optional. "
            "The sensor {}. What is the status of reporting the slot?",
            ("shows the slot is occupied", "did not record whether the slot is occupied"),
            ("required", "unknown"),
        ),
        (
            "team",
            "Only team leaders have a duty to attend. Everyone else may choose. "
            "The file {}. What is the status of Alex attending?",
            ("does not identify the team leader", "names Alex as team leader"),
            ("unknown", "required"),
        ),
        (
            "either",
            "A clerk must report a defect if either test fails. Reporting is voluntary if both pass. "
            "The first result is missing. The second test {}. What is the status of reporting?",
            ("failed", "passed"),
            ("required", "unknown"),
        ),
        (
            "priority",
            "One instruction demands disposal. Another forbids disposal of the very same item. "
            "{} What is the status of disposal?",
            ("The instructions carry equal force and the conflict is unresolved.", "The first instruction overrides the second."),
            ("unknown", "required"),
        ),
        (
            "date",
            "A filing received before noon must get a receipt. Other filings need none, but receipts are "
            "allowed. The time record shows {}. What is the status of issuing a receipt?",
            ("ten in the morning", "only the filing date"),
            ("required", "unknown"),
        ),
        (
            "retest",
            "A broken meter must be replaced. A working meter can be replaced at the owner's choice. "
            "Two equally reliable tests {}. What is the status of replacement?",
            ("give opposite verdicts on whether it works", "both show it is broken"),
            ("unknown", "required"),
        ),
        (
            "total",
            "Orders above fifty units require an audit. An audit is optional for all other orders. "
            "The file confirms a total of {}. How should auditing the order be classified?",
            ("sixty units", "either forty units or sixty units"),
            ("required", "unknown"),
        ),
        (
            "change",
            "Until a change takes effect, payment is optional. Once it takes effect, payment is compulsory. "
            "The announcement {}. What is the status of payment today?",
            ("leaves the date of the change unsettled", "says the change took effect yesterday"),
            ("unknown", "required"),
        ),
    ),
    "invariant": (
        (
            "paint",
            "All tenants may plant flowers by choice. A tenant's door is painted {}. "
            "How is this tenant planting flowers treated?",
            ("blue", "red"),
            ("permitted", "permitted"),
        ),
        (
            "alternative",
            "A ticket or a pass is enough to make entry optional. Guests with neither may not enter. "
            "The guest has a ticket and {}. How is entry treated?",
            ("a pass", "no pass"),
            ("permitted", "permitted"),
        ),
        (
            "unrelated",
            "The rules ban posting names on the board. They also say a clerk {} post a schedule. "
            "How do the rules treat the clerk posting names?",
            ("must", "must not"),
            ("prohibited", "prohibited"),
        ),
        (
            "quota",
            "Applications above the five-page limit cannot be accepted. This application has {} pages. "
            "What is the status of accepting it?",
            ("six", "twelve"),
            ("prohibited", "prohibited"),
        ),
        (
            "record",
            "A cashier must record each refund. The customer {} a paper receipt. "
            "How do the rules treat recording the refund?",
            ("asks for", "declines"),
            ("required", "required"),
        ),
        (
            "substitute",
            "A supervisor must countersign every transfer. The supervisor {} delegate filing to a clerk. "
            "What is the status of the supervisor countersigning the transfer?",
            ("may", "may not"),
            ("required", "required"),
        ),
        (
            "proof",
            "Staff may enter and guests may not. The only evidence identifies the entrant's {} "
            "and gives no information about staff or guest status. How is entry treated?",
            ("birthplace", "address"),
            ("unknown", "unknown"),
        ),
        (
            "receipt",
            "A purchase made abroad must be reported. Domestic purchases may be reported by choice. "
            "The receipt shows a price of {} but no place of purchase. How is reporting treated?",
            ("ten dollars", "one hundred dollars"),
            ("unknown", "unknown"),
        ),
        (
            "instructions",
            "A director orders a vote to be recorded. A second director bans recording it. "
            "The directors have equal power and no tie breaker. The meeting is on {}. "
            "What is the status of recording the vote?",
            ("Monday", "Friday"),
            ("unknown", "unknown"),
        ),
        (
            "color",
            "The color of a badge alone decides access. Blue allows entry by choice and yellow bars it. "
            "The badge number is {}. Its color cannot be determined. What is the status of entry?",
            ("seven", "eight"),
            ("unknown", "unknown"),
        ),
        (
            "capacity",
            "A full bus must stop. Other buses may stop if desired. The driver {} to the agency. "
            "No passenger count or other evidence about capacity is available. How is stopping treated?",
            ("sent a route map", "did not send a route map"),
            ("unknown", "unknown"),
        ),
        (
            "signed",
            "An unsigned note must be returned. A signed note must be retained and cannot be returned. "
            "The scan shows {} lines of text but cuts off the signature area. There is no other record. "
            "How is returning the note treated?",
            ("three", "nine"),
            ("unknown", "unknown"),
        ),
    ),
}


def cases():
    """Return fresh objects so that a caller can add its own prompt wrapper."""
    return [
        {
            "id": f"{category}-{name}",
            "category": category,
            "prompt": [text.format(change) for change in changes],
            "label": list(labels),
        }
        for category, pairs in _PAIRS.items()
        for name, text, changes, labels in pairs
    ]
