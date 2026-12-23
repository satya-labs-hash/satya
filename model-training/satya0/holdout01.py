"""Final held-out set. Each miniature rulebook is fictional and self-contained.

Read the question as asking for the normative status of the named act under
the stated rule. Optional conduct is permitted. A duty is required. A ban
is prohibited. If the provided facts do not resolve the question, use unknown.
"""


_ITEMS = {
    "modality": (
        (
            "crane",
            "A dock rule says the crane operator {} call the tower before lifting a container. "
            "How does the rule treat calling the tower before a lift?",
            ("must", "may choose to"),
            ("required", "permitted"),
        ),
        (
            "flour",
            "The bakery code makes it {} to add salt to the dough. "
            "What is the status of a baker adding salt?",
            ("optional", "unlawful"),
            ("permitted", "prohibited"),
        ),
        (
            "names",
            "For each race, the sailing club {} teams to display the skipper's name on the sail. "
            "How does the club treat displaying that name?",
            ("forbids", "requires"),
            ("prohibited", "required"),
        ),
        (
            "night",
            "The building manager says that leaving the lobby lights on overnight {}. "
            "How does this instruction apply to leaving those lights on overnight?",
            ("is a duty of the caretaker", "is against the rules"),
            ("required", "prohibited"),
        ),
        (
            "stone",
            "The garden charter says that a plot holder {} put a stone border around the plot. "
            "How is installing that border treated?",
            ("may not", "may but need not"),
            ("prohibited", "permitted"),
        ),
        (
            "route",
            "The daily route plan lists a stop at the fountain as {} for every tour guide. "
            "What is the status of a guide making that stop?",
            ("a personal choice", "a compulsory part of the tour"),
            ("permitted", "required"),
        ),
        (
            "thermometer",
            "At the dairy, a technician {} check the thermometer before each shift. "
            "What is the status of that check?",
            ("has to", "is free to"),
            ("required", "permitted"),
        ),
        (
            "recording",
            "At the listening room, playing a recording twice is {}. "
            "How is playing it a second time treated?",
            ("left to the listener's discretion", "strictly off limits"),
            ("permitted", "prohibited"),
        ),
        (
            "captain",
            "The launch instructions read, '{} a lookout at the bow.' "
            "What is the status of posting a lookout there?",
            ("Do not post", "Always post"),
            ("prohibited", "required"),
        ),
        (
            "receipt",
            "The camp director directs the cook {} a meal for the night watch. "
            "How do these orders treat preparing that meal?",
            ("to prepare", "not to prepare"),
            ("required", "prohibited"),
        ),
        (
            "tunnel",
            "Cyclists {} walk their bikes through the tunnel under the new signs. "
            "What is the status of walking a bike through it?",
            ("are not allowed to", "have the option to"),
            ("prohibited", "permitted"),
        ),
        (
            "number",
            "Printing a serial number inside each case {} under the packing instructions. "
            "How do the instructions treat printing the number there?",
            ("is voluntary", "is mandatory"),
            ("permitted", "required"),
        ),
    ),
    "exception": (
        (
            "rehearsal",
            "Everyone on the recording crew must arrive early, except sound editors, who may choose. "
            "Ari is on the crew as a {}. How does the rule treat Ari arriving early?",
            ("camera operator", "sound editor"),
            ("required", "permitted"),
        ),
        (
            "trail",
            "Walkers can choose to use any trail except one marked for repair. Those trails are closed to walkers. "
            "This trail {}. How is walking on it treated?",
            ("has no repair marking", "is marked for repair"),
            ("permitted", "prohibited"),
        ),
        (
            "antenna",
            "No technician may lower the antenna except in a storm, when the technician must lower it. "
            "The weather station reports {}. What is the status of lowering the antenna?",
            ("clear weather", "a storm"),
            ("prohibited", "required"),
        ),
        (
            "rubbish",
            "The cleaning crew must remove every bag except those marked for inspection. "
            "Removing one marked for inspection is forbidden. This bag {}. How is removing it treated?",
            ("has no marks", "carries the inspection mark"),
            ("required", "prohibited"),
        ),
        (
            "bicycle",
            "Bicycles are banned from the square. An exception lets couriers ride through if they wish. "
            "Ben {} a courier. How is Ben riding through the square treated?",
            ("is not", "is"),
            ("prohibited", "permitted"),
        ),
        (
            "flag",
            "Flying the port flag is generally optional. On festival days every vessel must fly it. "
            "Today {} a festival day. What is the status of flying the flag today?",
            ("is not", "is"),
            ("permitted", "required"),
        ),
        (
            "exam",
            "Every recruit must take the swimming test. Recruits with a rescue badge are exempt and "
            "may take it voluntarily. This recruit {} a rescue badge. How is taking the test treated?",
            ("lacks", "holds"),
            ("required", "permitted"),
        ),
        (
            "wool",
            "The fair allows sellers to bring any wool they choose, with one exception. "
            "Wool treated with oil is banned. This wool {} treated with oil. How is bringing it treated?",
            ("was not", "was"),
            ("permitted", "prohibited"),
        ),
        (
            "flood",
            "Pumping water from the basin is forbidden unless the flood warning is active. "
            "During a warning the operator must pump. The warning {} active. What is the status of pumping now?",
            ("is not", "is"),
            ("prohibited", "required"),
        ),
        (
            "inspection",
            "Drivers must show their papers at each checkpoint except at the west checkpoint, where "
            "showing papers is banned. A driver is at the {} checkpoint. How is showing papers there treated?",
            ("east", "west"),
            ("required", "prohibited"),
        ),
        (
            "telephone",
            "A museum bans calls in its galleries. Only in the reception gallery may guests choose "
            "to make calls. A guest stands in the {} gallery. What is the status of making a call there?",
            ("sculpture", "reception"),
            ("prohibited", "permitted"),
        ),
        (
            "survey",
            "Completing the survey is voluntary for residents, except that council members must complete it. "
            "This resident {} a council member. How is completing the survey treated?",
            ("is not", "is"),
            ("permitted", "required"),
        ),
    ),
    "evidence": (
        (
            "cargo",
            "A cargo train must use the lower track. A passenger train may choose either track. "
            "The station list identifies this as a {} train. How is using the lower track treated?",
            ("cargo", "passenger"),
            ("required", "permitted"),
        ),
        (
            "payment",
            "Residents can choose to buy a season ticket. Nonresidents cannot buy one. "
            "The current roll confirms that Lee {} in the district. What is the status of Lee buying a season ticket?",
            ("lives", "does not live"),
            ("permitted", "prohibited"),
        ),
        (
            "tank",
            "When the gauge shows empty, the pump must stay off. When it shows full, the pump must run. "
            "The gauge reads {}. How is running the pump treated?",
            ("empty", "full"),
            ("prohibited", "required"),
        ),
        (
            "piano",
            "The stage crew must move the piano if the conductor signs the order. "
            "Without that signature, moving it is banned. The order {} the conductor's signature. "
            "How is moving the piano treated?",
            ("bears", "lacks"),
            ("required", "prohibited"),
        ),
        (
            "distance",
            "Inside the marked line camping is banned. Outside it hikers may camp at will. "
            "The map places the site {} the line. How is camping here treated?",
            ("inside", "outside"),
            ("prohibited", "permitted"),
        ),
        (
            "boxes",
            "A cart carrying more than four boxes needs a second handler. With four or fewer, a second "
            "handler is optional. There are {} boxes on this cart. What is the status of assigning a second handler?",
            ("four", "five"),
            ("permitted", "required"),
        ),
        (
            "forecast",
            "The morning forecast decides the plan. Rain makes covering the tools necessary. "
            "In dry weather the crew may cover them by choice. The morning forecast predicts {}. "
            "How is covering the tools treated?",
            ("rain", "dry weather"),
            ("required", "permitted"),
        ),
        (
            "ink",
            "A blank page may be reused at the writer's discretion. A page with any ink on it cannot be reused. "
            "The scan shows {}. What is the status of reusing this page?",
            ("a completely blank page", "one ink mark"),
            ("permitted", "prohibited"),
        ),
        (
            "light",
            "A steady signal bars departure. A flashing signal orders immediate departure. "
            "The signal was {}. What is the status of departing at that moment?",
            ("steady", "flashing"),
            ("prohibited", "required"),
        ),
        (
            "admission",
            "The host must admit a band with a confirmed booking and must refuse all other bands. "
            "The final booking list shows the band's reservation as {}. How is admitting the band treated?",
            ("confirmed", "cancelled"),
            ("required", "prohibited"),
        ),
        (
            "delivery",
            "A parcel may be collected at will once both identity and payment are verified. "
            "Collection is blocked if either check fails. Identity was verified and the payment check {}. "
            "What is the status of collecting the parcel?",
            ("failed", "passed"),
            ("prohibited", "permitted"),
        ),
        (
            "snow",
            "A reading below zero calls for immediate clearance of the steps. At zero or above, "
            "the caretaker can decide whether to clear them. The reading is {}. How is clearing the steps treated?",
            ("zero", "one degree below zero"),
            ("permitted", "required"),
        ),
    ),
    "unknown": (
        (
            "rent",
            "Tenants who renew may choose to keep a locker. Those who do not renew must empty and surrender it. "
            "The lease file {}. How is keeping this tenant's locker treated?",
            ("confirms renewal", "has no record of whether the tenant renewed"),
            ("permitted", "unknown"),
        ),
        (
            "gate",
            "The park admits visitors at their choice on open days and denies entry on closed days. "
            "Today's calendar entry {}. What is the status of a visitor entering today?",
            ("cannot be read", "says the park is open"),
            ("unknown", "permitted"),
        ),
        (
            "rain",
            "The arena allows practice in dry conditions but bars it during rainfall. "
            "The only weather report {}. How is practicing now treated?",
            ("confirms that rain is falling now", "gives only the wind speed"),
            ("prohibited", "unknown"),
        ),
        (
            "list",
            "Candidates on the final list may attend the debate by choice. All others are barred. "
            "The file {}. How is Nora attending the debate treated?",
            ("does not include the final list", "includes a final list without Nora's name"),
            ("unknown", "prohibited"),
        ),
        (
            "check",
            "A safety check is mandatory after a collision and voluntary after other events. "
            "The incident log {}. What is the status of a safety check after this incident?",
            ("records a collision", "gives the time but leaves the type of incident blank"),
            ("required", "unknown"),
        ),
        (
            "box",
            "Boxes heavier than eight pounds must carry a label. Other boxes can be labeled by choice. "
            "This box {}. How is adding a label treated?",
            ("has not been weighed and its weight is unrecorded", "weighs nine pounds"),
            ("unknown", "required"),
        ),
        (
            "fishing",
            "A local fisher may choose to use a net. A visiting fisher must use a net. "
            "The only permit {}. How is this fisher using a net treated?",
            ("identifies the fisher as local", "omits the fisher's local or visiting status"),
            ("permitted", "unknown"),
        ),
        (
            "prize",
            "A tied result makes a second contest optional. A clear winner rules out a second contest. "
            "The only score sheet {}. What is the status of holding a second contest?",
            ("is missing the final scores", "shows a tie"),
            ("unknown", "permitted"),
        ),
        (
            "bench",
            "The club bans the use of a broken bench. Members can choose to use a sound bench. "
            "The maintenance log {}. What is the status of using that bench?",
            ("states the bench is broken", "does not record the condition of the bench"),
            ("prohibited", "unknown"),
        ),
        (
            "platform",
            "An assistant with clearance is free to climb the platform. An assistant without clearance "
            "cannot climb it. The clerk {}. How is this assistant climbing the platform treated?",
            ("can find no information about clearance", "confirms the assistant has no clearance"),
            ("unknown", "prohibited"),
        ),
        (
            "delivery",
            "The courier must obtain a signature for registered mail. For ordinary mail a signature "
            "is optional. The parcel record {}. How is obtaining a signature treated?",
            ("shows registered mail", "leaves the mail category blank"),
            ("required", "unknown"),
        ),
        (
            "orchard",
            "A grower must cover the fruit if frost is forecast. Covering is voluntary otherwise. "
            "The forecast {}. What is the status of covering the fruit?",
            ("was not included in the file", "predicts frost"),
            ("unknown", "required"),
        ),
    ),
    "invariant": (
        (
            "drum",
            "The parade rules let any drummer carry a spare drum at will. "
            "A drummer wears a {} coat. How is carrying a spare drum treated?",
            ("black", "white"),
            ("permitted", "permitted"),
        ),
        (
            "lens",
            "Observers must not touch the lens. They {} bring a notebook. "
            "What is the status of an observer touching the lens?",
            ("may", "must"),
            ("prohibited", "prohibited"),
        ),
        (
            "log",
            "All guides have a duty to sign the trail log. A guide leads {} walkers. "
            "What is the status of the guide signing the log?",
            ("two", "twelve"),
            ("required", "required"),
        ),
        (
            "age",
            "Only visitors over eighteen are free to borrow a canoe. Anyone younger or exactly eighteen "
            "is barred. The only record gives the visitor's {} but no age. How is borrowing a canoe treated?",
            ("name", "phone number"),
            ("unknown", "unknown"),
        ),
        (
            "studio",
            "The small studio bans food. The large studio allows it by choice. "
            "The large studio is booked for {}. How is bringing food to the booked studio treated?",
            ("Tuesday", "Thursday"),
            ("permitted", "permitted"),
        ),
        (
            "sample",
            "A fresh batch must be tested. Testing an older batch is forbidden. "
            "Two equally credible inspectors disagree about freshness. The batch is in a {} container. "
            "What is the status of testing it?",
            ("glass", "metal"),
            ("unknown", "unknown"),
        ),
        (
            "bridge",
            "Crossing is optional when the bridge is open and forbidden when it is closed. "
            "The traveler is carrying {}. The bridge is closed. How is crossing treated?",
            ("a suitcase", "no luggage"),
            ("prohibited", "prohibited"),
        ),
        (
            "relief",
            "The day supervisor must report in person. The night supervisor may choose to do so. "
            "The day supervisor's name is {}. How is that supervisor reporting in person treated?",
            ("Kim", "Jo"),
            ("required", "required"),
        ),
        (
            "access",
            "A research desk requires access for licensed readers and bans it for others. "
            "The application contains {} references but gives no evidence of licensing. "
            "What is the status of granting this reader access?",
            ("two", "three"),
            ("unknown", "unknown"),
        ),
        (
            "origin",
            "The nursery must isolate imported seeds. It may isolate domestic seeds if desired. "
            "The domestic seed packet recommends planting in {}. How is isolation treated?",
            ("spring", "autumn"),
            ("permitted", "permitted"),
        ),
        (
            "duty",
            "The first volunteer must clean the shelter. All later arrivals are barred from cleaning. "
            "The first volunteer brought {}. How is that volunteer cleaning treated?",
            ("a broom", "a bucket"),
            ("required", "required"),
        ),
        (
            "wings",
            "The east wing allows music by choice. The west wing bans music. "
            "The organizer reserved a room in the west wing for {}. "
            "What is the status of playing music in the reserved room?",
            ("a meeting", "a meal"),
            ("prohibited", "prohibited"),
        ),
    ),
}


def cases():
    """Create paired questions without wrappers or suggested answers in the input."""
    return [
        {
            "id": f"holdout-{category}-{key}",
            "category": category,
            "prompt": [text.format(variant) for variant in variants],
            "label": list(labels),
        }
        for category, items in _ITEMS.items()
        for key, text, variants, labels in items
    ]
