"""Domain knowledge packs: what a BA who already knows the field would bring.

Why this exists
---------------
Every generator in this app previously saw only the uploaded documents. That
makes the output competent but generic: it can tell you a requirement is
ambiguous, but it cannot tell you that a patient-intake system has said
nothing about record retention, because it has no idea what a patient-intake
system normally has to cover. A BA with ten years in healthcare notices the
absence. The model, reading one brief in isolation, does not.

A pack is the standing knowledge for a field: the use cases that normally
exist, the roles that normally exist, requirements that are usually needed,
and compliance points that usually have to be confirmed. It is applied to a
project and fed to every generation as background.

The dangerous failure mode, and the design that avoids it
---------------------------------------------------------
A pack must never become a source of invented facts. If a pack says
healthcare systems usually integrate with an EHR, the model must not go on to
state that *this* client integrates with Epic. So:

  * Packs are injected as clearly-labelled background, never as source
    content, with an explicit instruction that nothing in them may be
    asserted as a fact about the client (see pack_context_block).
  * Compliance points are written as things to CONFIRM, not as findings. The
    output of a pack should be a question for a stakeholder, not an answer.
  * A gap raised because the pack expected something is typed separately
    ("Domain Expectation") so a reader can always tell a document-grounded
    finding from a domain-knowledge one.

Provenance
----------
Every pack carries a `provenance` of "expert-verified" or "ai-generated".
Everything here is currently "ai-generated": it was written from general
domain knowledge and has NOT been reviewed by a licensed practitioner,
compliance officer or attorney. That label is surfaced in the UI on purpose.
Do not change a pack to "expert-verified" because it looks right — change it
only when a named human in that field has actually reviewed it, and record
who in `verified_by`.

Nothing here is legal advice, and the compliance points are prompts for a
conversation with the client's own compliance function, not a checklist that
establishes compliance.

Adding a pack: copy the shape below. Keep compliance points phrased as
"Confirm ..." and keep each list short enough to stay readable in the UI.
"""

PROVENANCE_AI = "ai-generated"
PROVENANCE_EXPERT = "expert-verified"

# A pack may declare `extends` to inherit a shared layer. NYC agency work has
# a large common surface -- FOIL, Local Law 30 language access, accessibility,
# state records retention, MWBE procurement -- that would otherwise be copied
# into every agency pack and drift out of step. The agency pack carries only
# what is specific to that agency's process.
BASE_PACKS = {
    "nyc_agency_baseline": {
        "id": "nyc_agency_baseline",
        "name": "NYC Agency Baseline",
        "industry": "Government & Public Sector",
        "provenance": PROVENANCE_AI,
        "verified_by": None,
        "overview": (
            "Cross-cutting context for a digital service run by a New York City agency. "
            "City agencies operate under the City Charter, are overseen by the Office of "
            "Technology and Innovation for technology standards, and procure under City "
            "procurement rules. Records are presumptively disclosable under the New York "
            "State Freedom of Information Law (FOIL, not the federal FOIA) and are kept "
            "under State Archives retention schedules. Note that some bodies Spruce works "
            "with are NOT city agencies: the MTA is a State public authority and NYCHA is "
            "a federally-overseen public housing authority, so confirm which rule set "
            "actually applies before relying on this layer."
        ),
        "use_cases": [
            "Accept a submission from a member of the public through a digital channel",
            "Route a case to the responsible unit and track it to closure",
            "Return a submission to the public for correction with a stated reason",
            "Notify a member of the public of a status change",
            "Produce a record set in response to a FOIL request",
            "Report on processing times and backlog to oversight",
        ],
        "roles": [
            "Member of the public / applicant / complainant",
            "Agency intake staff",
            "Agency reviewer or inspector",
            "Supervisor / approving official",
            "Records Access Officer (FOIL)",
            "Agency privacy or legal counsel",
            "OTI or agency IT administrator",
        ],
        "default_requirements": [
            "The public-facing service meets the agency's accessibility standard",
            "Content is available in the languages the agency's language access plan requires",
            "Every decision affecting the public records who made it, when, and why",
            "Records can be exported as a complete set for a FOIL response",
            "Records are retained and disposed of per the applicable retention schedule",
            "Access to personally identifying information is role-based and logged",
        ],
        "compliance_points": [
            "Confirm the accessibility standard required and who signs off (commonly WCAG 2.1 AA / Section 508)",
            "Confirm Local Law 30 language access obligations and which languages apply",
            "Confirm FOIL disclosure scope and which fields are exempt from release",
            "Confirm the NYS Archives retention schedule that governs these records",
            "Confirm obligations under the NYC Identifying Information Law before sharing data with another entity",
            "Confirm NY SHIELD Act data security obligations for private information",
            "Confirm whether the agency's privacy office must review the data collected",
            "Confirm consent requirements before automated SMS or voice notifications",
            "Confirm MWBE and procurement requirements that constrain the build or vendors",
            "Confirm whether any automated decision logic needs human review or disclosure",
        ],
    },
}

PACKS = {
    # --- NYC / regional public-sector agency packs -----------------------
    # These carry only what is specific to the agency; the shared NYC
    # obligations live in BASE_PACKS["nyc_agency_baseline"] via `extends`.
    # System names below are the publicly-known ones and are deliberately
    # phrased as things to confirm rather than as established fact.

    "nyc_dob": {
        "id": "nyc_dob",
        "name": "Buildings: Permitting, Plan Review & Inspections",
        "industry": "NYC Agencies",
        "provenance": PROVENANCE_AI,
        "verified_by": None,
        "extends": "nyc_agency_baseline",
        "overview": (
            "The Department of Buildings regulates construction and building safety: it "
            "reviews filings by licensed design professionals, issues permits, licenses "
            "trades, inspects work, issues violations, and signs off with certificates of "
            "occupancy. Much filing moved to the DOB NOW platform. The work is "
            "professional-to-agency rather than citizen-to-agency for filings, but "
            "citizen-to-agency for complaints, and the two streams meet on the same "
            "property record. Enforcement actions are adjudicated at OATH."
        ),
        "use_cases": [
            "Accept a job filing from a licensed design professional",
            "Perform plan examination and raise objections",
            "Resolve objections and re-submit a filing",
            "Issue, renew or revoke a work permit",
            "License and renew a trade (electrician, plumber, rigger, hoist operator)",
            "Schedule and record a field inspection",
            "Issue a violation and refer it for adjudication",
            "Record a stop-work order and its rescission",
            "Intake a public complaint about a property and route it for inspection",
            "Issue a temporary or final certificate of occupancy",
            "File and track device inspections (elevator, boiler, facade)",
            "Expose property-level filing history to the public",
        ],
        "roles": [
            "Licensed design professional (architect / engineer) filing work",
            "Permit applicant / general contractor",
            "Plan examiner",
            "Field inspector",
            "Borough or unit supervisor",
            "Licensing unit staff",
            "Complainant (member of the public)",
            "OATH hearing officer",
        ],
        "default_requirements": [
            "A filing is tied to a property identifier (BIN / BBL) that survives address changes",
            "Objections raised during plan review are itemised and individually resolvable",
            "Professional certification of a filing is recorded with the professional's licence",
            "Inspection outcomes are recorded in the field with evidence attached",
            "Violation issuance produces the record needed for an OATH proceeding",
            "A stop-work order is visible to anyone looking at the property record",
            "Permit status and expiry are visible to the public",
            "Filing history for a property can be reconstructed in full",
        ],
        "compliance_points": [
            "Confirm which Construction Codes cycle and Zoning Resolution provisions govern the filings in scope",
            "Confirm how DOB NOW is expected to interoperate with this system, if at all",
            "Confirm professional certification rules and the audit regime that backs them",
            "Confirm the evidentiary standard a violation record must meet for OATH adjudication",
            "Confirm Local Law requirements in scope (e.g. facade inspection, energy benchmarking, elevator devices)",
            "Confirm what property and filing data must be published as open data",
            "Confirm how complaint-derived personal information is protected from public release",
            "Confirm fee schedules, waivers and refund handling",
        ],
    },

    "nyc_dohmh": {
        "id": "nyc_dohmh",
        "name": "Health: Inspections, Permits & Vital Records",
        "industry": "NYC Agencies",
        "provenance": PROVENANCE_AI,
        "verified_by": None,
        "extends": "nyc_agency_baseline",
        "overview": (
            "The Department of Health and Mental Hygiene both regulates and delivers: it "
            "permits and inspects food service establishments, child care, pools and other "
            "regulated premises under the NYC Health Code; it issues vital records; and it "
            "runs clinical and public-health programmes. That split matters for design. "
            "Regulatory work is enforcement-shaped and largely public. Clinical and "
            "surveillance work touches protected health information and is not. A system "
            "spanning both needs those boundaries drawn explicitly."
        ),
        "use_cases": [
            "Issue and renew a permit for a regulated establishment",
            "Schedule and conduct a cyclical inspection",
            "Score an inspection and assign a letter grade",
            "Record violations and issue a notice returnable to OATH",
            "Process a re-inspection or grade appeal",
            "Intake a public complaint about a premises and triage it",
            "Issue a certified copy of a vital record to an entitled requester",
            "Receive a reportable disease notification from a provider",
            "Run an outbreak investigation across linked cases",
            "Publish inspection results as open data",
        ],
        "roles": [
            "Permit holder / establishment operator",
            "Public health sanitarian or inspector",
            "Inspection supervisor",
            "Vital records clerk",
            "Epidemiologist / surveillance analyst",
            "Clinical programme staff",
            "Complainant (member of the public)",
            "Agency privacy officer",
        ],
        "default_requirements": [
            "An inspection record is attributable to an inspector and timestamped in the field",
            "Scoring logic is versioned so a historical grade can be explained",
            "An operator can see the basis of a score and how to contest it",
            "Vital record release checks the requester's entitlement before disclosure",
            "Surveillance data holding identifiable health information is segregated from regulatory data",
            "Open data extracts exclude fields that identify individuals",
            "Inspections can be recorded offline and synchronised later",
            "Case linkage in an investigation is reversible and auditable",
        ],
        "compliance_points": [
            "Confirm which NYC Health Code articles and State Sanitary Code provisions apply",
            "Confirm whether any component is a HIPAA covered entity or business associate",
            "Confirm entitlement rules and identity proofing for vital record requests",
            "Confirm the legal basis for communicable disease reporting and who may access it",
            "Confirm de-identification standard applied before publishing open data",
            "Confirm retention for inspection, permit and vital records separately -- they differ",
            "Confirm how grade and inspection appeals are adjudicated and recorded",
            "Confirm restrictions on sharing identifiable data with other agencies",
        ],
    },

    "nyc_parks": {
        "id": "nyc_parks",
        "name": "Parks: Permits, Forestry & Property Operations",
        "industry": "NYC Agencies",
        "provenance": PROVENANCE_AI,
        "verified_by": None,
        "extends": "nyc_agency_baseline",
        "overview": (
            "NYC Parks manages a very large, geographically dispersed property portfolio and "
            "the public's use of it. The work divides into permitting (special events, "
            "athletic fields, filming, concessions), asset and forestry operations (street "
            "trees, playgrounds, structures) driven heavily by 311 service requests, and "
            "capital project delivery. Most records are location-anchored, so property and "
            "asset identity is usually the hard modelling problem rather than the workflow."
        ),
        "use_cases": [
            "Apply for a special event or athletic field permit",
            "Check availability of a park asset for a requested date",
            "Review, approve, condition or deny a permit application",
            "Collect fees and handle refunds for a cancelled event",
            "Receive a 311 service request about a tree, playground or structure",
            "Inspect a street tree and schedule pruning or removal",
            "Dispatch and close out a field work order",
            "Record a playground or facility safety inspection",
            "Track a capital project from scoping through completion",
            "Administer a concession or license agreement",
        ],
        "roles": [
            "Permit applicant (resident, organisation, production company)",
            "Permit office staff",
            "Borough or park administrator",
            "Forestry inspector / arborist",
            "Field crew / maintenance worker",
            "Capital project manager",
            "311 intake channel",
            "Concessions / revenue staff",
        ],
        "default_requirements": [
            "Every record is anchored to a park, asset or tree identifier, not just an address",
            "Permit conflicts for the same asset and time are prevented at submission",
            "Service requests from 311 arrive with enough detail to dispatch without a callback",
            "Field staff can record work and evidence without connectivity",
            "A requester can see the status of their service request",
            "Work order closure records what was actually done, not just that it closed",
            "Seasonal and weather-driven closures are reflected in availability",
            "Fee calculation and refunds reconcile with the financial system of record",
        ],
        "compliance_points": [
            "Confirm how this integrates with NYC 311 and who owns the service-level commitment",
            "Confirm the asset identifier scheme of record and its authority",
            "Confirm insurance and indemnification evidence required for event permits",
            "Confirm permit categories carrying First Amendment considerations and their different rules",
            "Confirm safety inspection frequency mandated for playgrounds and structures",
            "Confirm what event and permit data must be published as open data",
            "Confirm accessibility obligations for the park facilities being permitted, not only the website",
            "Confirm fee authority and refund policy for each permit category",
        ],
    },

    "nycha": {
        "id": "nycha",
        "name": "NYCHA: Public Housing & Section 8 Operations",
        "industry": "NYC Agencies",
        "provenance": PROVENANCE_AI,
        "verified_by": None,
        "extends": "nyc_agency_baseline",
        "overview": (
            "NYCHA is a public housing authority, not a city agency, and that distinction "
            "drives its requirements: it is funded and regulated by HUD, operates under "
            "federal public housing and Housing Choice Voucher (Section 8) rules, and has "
            "operated under federal oversight with binding commitments on lead, mold, heat, "
            "elevators and pests. The dominant workflows are maintenance work orders, annual "
            "recertification and rent calculation, waitlist and eligibility, and inspections. "
            "Deadlines here are often legally binding rather than service targets."
        ),
        "use_cases": [
            "Receive a maintenance request from a resident and create a work order",
            "Schedule, dispatch and close a work order, including skilled-trade referral",
            "Track a work order against a mandated completion deadline",
            "Conduct an apartment or building inspection and record conditions",
            "Perform annual income recertification and recalculate rent",
            "Administer the waitlist and determine eligibility for an applicant",
            "Issue and port a Housing Choice Voucher",
            "Inspect a Section 8 unit for housing quality standards",
            "Record and escalate a lead, mold, heat or elevator condition",
            "Process a resident grievance or reasonable accommodation request",
            "Produce reporting required by HUD and the federal monitor",
        ],
        "roles": [
            "Resident / household member",
            "Voucher holder and participating landlord",
            "Property management staff",
            "Caretaker / maintenance worker / skilled trade",
            "Property manager",
            "Housing assistant (recertification and eligibility)",
            "Inspector",
            "Compliance and reporting staff",
        ],
        "default_requirements": [
            "A work order carries the mandated deadline that applies to its condition type",
            "Conditions subject to binding commitments are flagged and escalated automatically",
            "Rent calculation shows the inputs and rule version used, and is reproducible",
            "A resident can see the status of their request without visiting the office",
            "Inspection findings create follow-on work orders rather than free text",
            "Reasonable accommodation requests are tracked separately with their own clock",
            "Income and household data access is role-restricted and logged",
            "Reporting extracts reconcile with the operational record",
        ],
        "compliance_points": [
            "Confirm which HUD regulations govern the programme in scope (public housing vs HCV differ)",
            "Confirm obligations arising from the federal monitor agreement and which conditions they cover",
            "Confirm mandated response and completion timeframes per condition type",
            "Confirm lead-safe work practice and record-keeping obligations",
            "Confirm Housing Quality Standards inspection criteria and re-inspection rules",
            "Confirm VAWA protections and confidentiality for affected households",
            "Confirm Section 504 / Fair Housing reasonable accommodation obligations and tracking",
            "Confirm limits on sharing resident income and household data, including with other agencies",
            "Confirm HUD reporting submissions the system must support",
        ],
    },

    "mta": {
        "id": "mta",
        "name": "MTA: Capital Delivery, Assets & Service Operations",
        "industry": "NYC Agencies",
        "provenance": PROVENANCE_AI,
        "verified_by": None,
        "extends": "nyc_agency_baseline",
        "overview": (
            "The MTA is a New York State public authority, so City rules do not "
            "automatically apply -- it has its own procurement regime under Public "
            "Authorities Law and its own board governance, while still being subject to "
            "State FOIL. Work tends to fall into capital programme delivery, asset "
            "management and state of good repair, service and incident management, and "
            "paratransit eligibility and trip management. Safety obligations and FTA "
            "funding conditions shape requirements more than citizen-facing workflow does."
        ),
        "use_cases": [
            "Scope and approve a capital project and its funding source",
            "Track a capital project against budget, schedule and milestone",
            "Run a procurement and record the award decision",
            "Maintain an asset register with condition and state-of-good-repair rating",
            "Plan and record preventive maintenance on an asset",
            "Record a service incident and its service impact",
            "Conduct a safety investigation and track corrective actions",
            "Determine eligibility for paratransit and manage trip booking",
            "Track station and facility accessibility status and upgrades",
            "Report performance to the board and to funding agencies",
        ],
        "roles": [
            "Capital project manager",
            "Procurement officer",
            "Asset manager / engineer",
            "Maintenance supervisor and crew",
            "Operations control / incident manager",
            "Safety officer",
            "Paratransit eligibility assessor",
            "Board reporting and performance analyst",
        ],
        "default_requirements": [
            "A project links to its funding source and the conditions attached to it",
            "Budget, schedule and scope changes are versioned with approval recorded",
            "Assets carry a stable identifier across maintenance, capital and incident records",
            "Incident records capture the service impact, not only the fault",
            "Corrective actions from a safety finding are tracked to closure",
            "Paratransit eligibility decisions record the assessment basis and appeal route",
            "Accessibility status per station is accurate and publicly reportable",
            "Performance figures published to the board are reproducible from source records",
        ],
        "compliance_points": [
            "Confirm that Public Authorities Law procurement rules apply rather than City rules",
            "Confirm FTA funding conditions, including Buy America and reporting, where federal money is involved",
            "Confirm applicable safety oversight regime and incident reporting obligations",
            "Confirm ADA obligations for paratransit eligibility, service criteria and station accessibility",
            "Confirm State FOIL handling and which commercial terms are exempt",
            "Confirm MTA records retention, which differs from City schedules",
            "Confirm board approval thresholds that the workflow must enforce",
            "Confirm obligations under any consent decree or settlement covering accessibility",
        ],
    },

    "healthcare_patient_access": {
        "id": "healthcare_patient_access",
        "name": "Patient Access & Intake",
        "industry": "Healthcare & Life Sciences",
        "provenance": PROVENANCE_AI,
        "verified_by": None,
        "overview": (
            "Patient access covers everything between a patient deciding to be seen and a "
            "clinician being able to treat them: registration, identity and insurance "
            "verification, consent, and the creation or matching of a medical record. In US "
            "provider organisations it sits on top of an EHR (commonly Epic or Cerner), "
            "exchanges data over HL7v2 or FHIR, and is governed by HIPAA. The work is "
            "high-volume, frequently interrupted, and often performed by staff who are also "
            "handling a queue of people in person, so degraded-mode behaviour matters as much "
            "as the happy path."
        ),
        "use_cases": [
            "Register a new patient and create a medical record",
            "Match an arriving patient to an existing record",
            "Detect and resolve a suspected duplicate record before chart creation",
            "Verify insurance eligibility and benefits with the payer",
            "Capture, store and retrieve signed consent forms",
            "Collect patient demographics and contact preferences",
            "Complete intake remotely before arrival (pre-registration)",
            "Estimate and collect patient financial responsibility",
            "Transmit completed intake to the EHR",
            "Operate during an outage of a downstream system (downtime procedure)",
            "Correct an intake error after submission",
            "Produce an audit trail of who accessed or changed a record",
        ],
        "roles": [
            "Patient / guarantor",
            "Registration or patient access clerk",
            "Patient access supervisor",
            "Financial counsellor",
            "Clinician receiving the record",
            "Health information management (HIM) / medical records",
            "Privacy or compliance officer",
            "Revenue cycle analyst",
            "Interface / integration engineer",
            "System administrator",
        ],
        "default_requirements": [
            "Staff authenticate through the organisation's existing identity provider (SSO)",
            "Access to patient records is role-based and least-privilege",
            "Every record view, create and amend is written to an immutable audit log",
            "Suspected duplicate records are surfaced to a human before a new chart is created",
            "Intake remains usable when an external verification service is unavailable",
            "Consent documents are retained for the organisation's stated retention period",
            "Patient-entered data is validated before it reaches the EHR",
            "A submitted intake can be corrected, with the correction itself auditable",
            "Interface failures to the EHR raise an operational alert rather than failing silently",
            "The patient-facing flow meets the organisation's accessibility standard",
        ],
        "compliance_points": [
            "Confirm which HIPAA rules apply (Privacy, Security, Breach Notification) and who the covered entity is",
            "Confirm minimum-necessary access rules for each role touching PHI",
            "Confirm whether a Business Associate Agreement is required for each third party in the flow",
            "Confirm the retention period and disposal method for consent forms and intake records",
            "Confirm audit log content, retention and who may review it",
            "Confirm encryption requirements for PHI in transit and at rest",
            "Confirm whether any substance-use treatment data brings 42 CFR Part 2 into scope",
            "Confirm the accessibility standard the patient-facing flow must meet (e.g. WCAG 2.1 AA, Section 508)",
            "Confirm language access obligations for limited-English-proficient patients",
            "Confirm breach notification responsibilities and timelines across the parties involved",
            "Confirm whether the system is subject to the ONC information-blocking provisions",
            "Confirm the downtime and business-continuity procedure the organisation requires",
        ],
    },

    "gov_licensing_permitting": {
        "id": "gov_licensing_permitting",
        "name": "Licensing & Permitting",
        "industry": "Government & Public Sector",
        "provenance": PROVENANCE_AI,
        "verified_by": None,
        "overview": (
            "Licensing and permitting systems take an application from a person or business, "
            "check it against a rule set, and produce a decision that carries legal weight. "
            "The decision must be explainable, appealable and auditable, and the record is "
            "usually subject to public-records law. The hard parts are rarely the happy path: "
            "they are returning an application for correction, handling incomplete evidence, "
            "renewals, fee handling and refunds, and the statutory clock running while an "
            "applicant is slow to respond."
        ),
        "use_cases": [
            "Submit a new application with supporting evidence",
            "Validate an application for completeness before review",
            "Assign or reassign an application to a reviewer",
            "Return an application to the applicant for correction, with a stated reason",
            "Approve, deny or conditionally approve an application",
            "Escalate an exception to a supervisor",
            "Calculate, collect and refund fees",
            "Renew an existing licence or permit",
            "Record and process an appeal of a decision",
            "Issue, suspend, reinstate or revoke a licence",
            "Respond to a public-records request against application data",
            "Report on processing times against statutory deadlines",
        ],
        "roles": [
            "Applicant (individual or business)",
            "Authorised representative or agent acting for an applicant",
            "Intake clerk",
            "Reviewer / licensing analyst",
            "Supervisor or approving official",
            "Inspector or field officer",
            "Finance / cashiering",
            "Records officer",
            "Appeals or hearing officer",
            "System administrator",
        ],
        "default_requirements": [
            "Every decision records the reviewer, the timestamp and the reason",
            "An application returned for correction states what must be fixed",
            "The statutory clock is tracked per application and is visible to staff and applicant",
            "Applicants can see the current status of their application without contacting staff",
            "Evidence documents are retained and linked to the application record",
            "Fee transactions are reconcilable against the financial system of record",
            "Role-based permissions separate submission, review and approval",
            "A complete audit history can be produced for any application",
            "Reassignment preserves the full prior history of the case",
            "The applicant-facing service meets the agency's accessibility standard",
        ],
        "compliance_points": [
            "Confirm the statute or regulation that establishes the decision criteria and appeal rights",
            "Confirm statutory or policy processing deadlines and what happens when one is missed",
            "Confirm which records are subject to public-records / FOIA disclosure and which are exempt",
            "Confirm the records retention schedule that applies to applications and decisions",
            "Confirm the accessibility standard required (commonly Section 508 / WCAG 2.1 AA)",
            "Confirm language access obligations for limited-English-proficient applicants",
            "Confirm PCI DSS scope if the system takes card payments for fees",
            "Confirm identity-proofing requirements and the assurance level needed",
            "Confirm consent requirements before automated SMS or voice notifications",
            "Confirm whether any decision logic constitutes automated decision-making needing human review",
            "Confirm what must be preserved for litigation hold",
            "Confirm security categorisation and the control baseline the agency applies",
        ],
    },

    "fs_loan_origination": {
        "id": "fs_loan_origination",
        "name": "Consumer Loan Origination",
        "industry": "Financial Services",
        "provenance": PROVENANCE_AI,
        "verified_by": None,
        "overview": (
            "Consumer loan origination runs from application through underwriting to funding. "
            "It is one of the most heavily regulated workflows in consumer software: the "
            "reasons for a decision, the timing of disclosures and the fairness of the "
            "underwriting model are all independently examinable. Much of the requirement "
            "surface is therefore about evidence — what was shown to the applicant, when, and "
            "what the system can later prove."
        ),
        "use_cases": [
            "Submit a loan application with applicant and income detail",
            "Verify identity and run required screening",
            "Pull and record a credit report with permissible purpose",
            "Verify income and employment",
            "Decision the application (approve, decline, counter-offer)",
            "Issue adverse action notice with specific reasons",
            "Present required disclosures and capture acknowledgement",
            "Generate and execute loan documents",
            "Fund the loan and book it to servicing",
            "Withdraw or cancel an in-flight application",
            "Handle a referred application through manual underwriting",
            "Produce a regulatory reporting extract",
        ],
        "roles": [
            "Applicant / co-applicant",
            "Loan officer",
            "Processor",
            "Underwriter",
            "Compliance officer",
            "Funding / disbursement operations",
            "Servicing hand-off",
            "Fraud / AML analyst",
            "Model risk / analytics",
            "System administrator",
        ],
        "default_requirements": [
            "Every decision stores the inputs, the model or rules version, and the reasons",
            "Adverse action reasons are specific and drawn from the actual decision factors",
            "Disclosure delivery and acknowledgement are timestamped and retrievable",
            "Credit report access records the permissible purpose",
            "Personally identifiable and financial data is encrypted in transit and at rest",
            "Separation of duties prevents one person originating and funding the same loan",
            "An application can be reconstructed exactly as it stood at decision time",
            "Manual overrides require a recorded justification and second approval",
            "Data retention and deletion follow the stated schedule",
            "Interfaces to bureaux and verification services fail safe, not open",
        ],
        "compliance_points": [
            "Confirm ECOA / Regulation B obligations, including adverse action timing and content",
            "Confirm FCRA obligations for pulling, using and disputing credit data",
            "Confirm TILA / Regulation Z disclosure content and timing",
            "Confirm GLBA safeguards and privacy notice requirements",
            "Confirm BSA/AML and customer identification program requirements",
            "Confirm fair lending testing and disparate impact review of the decision logic",
            "Confirm model risk governance expectations if a model drives decisions",
            "Confirm e-signature validity requirements (ESIGN / UETA)",
            "Confirm state-level licensing, rate and fee limits that apply",
            "Confirm record retention periods for applications, decisions and disclosures",
            "Confirm complaint handling and UDAAP review expectations",
            "Confirm what must be reproducible for a regulatory examination",
        ],
    },
}

# Every pack that can be applied to a project, base layers included: a project
# at an agency with no pack of its own still benefits from the NYC baseline.
def all_packs():
    merged = dict(BASE_PACKS)
    merged.update(PACKS)
    return merged


def packs_by_industry():
    """Industry -> pack ids, for grouping the picker."""
    grouped = {}
    for pack in all_packs().values():
        grouped.setdefault(pack["industry"], []).append(pack["id"])
    for ids in grouped.values():
        ids.sort(key=lambda i: all_packs()[i]["name"])
    # NYC agencies first: that is who most of this work is for.
    order = sorted(grouped, key=lambda k: (k != "NYC Agencies", k))
    return {k: grouped[k] for k in order}


def get_pack(pack_id):
    return all_packs().get(pack_id) if pack_id else None


def pack_label(pack_id):
    pack = get_pack(pack_id)
    if not pack:
        return "None — no domain pack applied"
    return f"{pack['name']} ({pack['industry']})"


def resolve_pack(pack_id):
    """A pack with its `extends` layer folded in.

    Returns None when the id is unknown. The agency pack's own items come
    first and the inherited layer follows, de-duplicated, so that reading the
    resolved pack top-down gives the specific before the generic. `sources`
    names every pack that contributed, which the UI shows so nobody is
    surprised by a compliance point they did not see in the agency pack.
    """
    pack = get_pack(pack_id)
    if not pack:
        return None
    parent = get_pack(pack.get("extends"))
    if not parent:
        resolved = dict(pack)
        resolved["sources"] = [pack["name"]]
        return resolved

    def merge(key):
        seen, out = set(), []
        for item in list(pack.get(key, [])) + list(parent.get(key, [])):
            if item not in seen:
                seen.add(item)
                out.append(item)
        return out

    resolved = dict(pack)
    for key in ("use_cases", "roles", "default_requirements", "compliance_points"):
        resolved[key] = merge(key)
    resolved["overview"] = f"{pack['overview']}\n\nWider context: {parent['overview']}"
    # The weaker of the two labels wins: an expert-verified agency pack
    # inheriting an ai-generated baseline is not fully expert-verified.
    if PROVENANCE_AI in (pack.get("provenance"), parent.get("provenance")):
        resolved["provenance"] = PROVENANCE_AI
    resolved["sources"] = [pack["name"], parent["name"]]
    return resolved


# Cap on how much pack text is injected into a prompt. A pack is background,
# not the subject: it must not crowd out the user's actual documents, which is
# what the model is supposed to be reasoning about. Sized to fit a resolved
# agency pack whole -- truncation here silently drops the compliance points,
# which sit last and are the most valuable part, so pack_context_block warns
# rather than quietly cutting them.
PACK_CONTEXT_MAX_CHARS = 9000


def pack_context_block(pack_id, max_chars=PACK_CONTEXT_MAX_CHARS):
    """The text injected into a system prompt for an applied pack.

    Returns "" when no pack is applied, so callers can concatenate
    unconditionally.

    The framing here is the whole safety mechanism. The model is told three
    things explicitly: this is typical-for-the-field knowledge, it is NOT
    evidence about this client, and anything it suggests should surface as a
    question rather than as an assertion. Without that, a pack turns a
    competent draft into a confident fabrication -- the model starts writing
    that the client uses an EHR because the pack mentioned one.
    """
    pack = resolve_pack(pack_id)
    if not pack:
        return ""

    def bullets(items):
        return "\n".join(f"  - {i}" for i in items)

    sources = " + ".join(pack["sources"])
    block = (
        "\n\n--- DOMAIN BACKGROUND (reference knowledge, NOT evidence about this client) ---\n"
        f"The analyst has applied the '{pack['name']}' domain pack "
        f"({pack['industry']}; knowledge drawn from: {sources}). This describes what is "
        "TYPICAL in this field. It is general knowledge, it was not derived from this "
        "client's documents, and it may not describe this client at all.\n\n"
        "How to use it:\n"
        "  - Use it to read the source material with an informed eye, and to notice what a "
        "practitioner in this field would expect to see addressed.\n"
        "  - Where the source material does not cover something this background suggests it "
        "should, raise it as an open question or a gap for a human to confirm.\n"
        "  - NEVER state anything from this section as a fact about this client, this project "
        "or this system. Do not write that the client uses a named system, is subject to a "
        "named regulation, or has a named role unless the SOURCE CONTENT says so.\n"
        "  - Where the source content and this background disagree, the source content wins.\n\n"
        f"Field overview: {pack['overview']}\n\n"
        f"Use cases typical in this field:\n{bullets(pack['use_cases'])}\n\n"
        f"Roles typical in this field:\n{bullets(pack['roles'])}\n\n"
        f"Requirements commonly needed in this field:\n{bullets(pack['default_requirements'])}\n\n"
        "Compliance points that usually need confirming (these are prompts for the client's "
        f"own compliance function, not findings):\n{bullets(pack['compliance_points'])}\n"
        "--- END DOMAIN BACKGROUND ---"
    )
    if len(block) > max_chars:
        raise ValueError(
            f"Domain pack '{pack_id}' renders to {len(block)} chars, over the "
            f"{max_chars} cap. Truncating here would silently drop the compliance "
            "points, which sit last. Shorten the pack or raise PACK_CONTEXT_MAX_CHARS "
            "deliberately."
        )
    return block


# Per-project domain notes: what a pack cannot know. The pack says what is
# typical for Buildings work; this says that THIS client runs an unsupported
# 2008 system, that the sponsor has already ruled out a mobile app, that
# "case" means something specific here. Same injection rules apply -- it is
# the analyst's own knowledge, so unlike a pack it MAY be treated as true
# about the client, but it is still not a substitute for the source documents.
DOMAIN_NOTES_MAX_CHARS = 4000


def notes_context_block(notes, max_chars=DOMAIN_NOTES_MAX_CHARS):
    notes = (notes or "").strip()
    if not notes:
        return ""
    if len(notes) > max_chars:
        notes = notes[:max_chars].rstrip() + " [...truncated]"
    return (
        "\n\n--- PROJECT DOMAIN NOTES (from the analyst on this engagement) ---\n"
        "Standing context the analyst recorded for this specific project. Treat this as "
        "accurate about the client, and factor it into everything you produce: it may "
        "resolve an apparent gap, rule an option out, or define a term. It does not "
        "replace the source content, and where it conflicts with the source content, say "
        "so rather than choosing silently.\n\n"
        f"{notes}\n"
        "--- END PROJECT DOMAIN NOTES ---"
    )
