"""CARC (claim adjustment reason code) table.

Each entry carries the code, what the payer is saying in plain English, the
category the denial falls into, and the usual first move. Wording here is a
working paraphrase for operations teams, not the official X12 text: payers
add their own policy on top of a code, so always read the payer's remark and
their policy before acting.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional

# Categories are the buckets denial teams actually work.
CATEGORIES = (
    "authorization",
    "eligibility",
    "coding",
    "medical_necessity",
    "timely_filing",
    "duplicate",
    "bundling",
    "coordination",
    "patient_responsibility",
    "contract",
    "documentation",
    "other",
)

CATEGORY_LABEL = {
    "authorization": "Authorization",
    "eligibility": "Eligibility and coverage",
    "coding": "Coding and data",
    "medical_necessity": "Medical necessity",
    "timely_filing": "Timely filing",
    "duplicate": "Duplicate",
    "bundling": "Bundling and NCCI",
    "coordination": "Coordination of benefits",
    "patient_responsibility": "Patient responsibility",
    "contract": "Contract and fee schedule",
    "documentation": "Documentation",
    "other": "Other",
}


@dataclass(frozen=True)
class Code:
    code: str
    description: str
    category: str
    fix: str
    group: str = "CO"

    def __post_init__(self) -> None:
        if self.category not in CATEGORIES:
            raise ValueError(f"{self.code}: unknown category {self.category!r}")

    @property
    def label(self) -> str:
        return f"{self.group}-{self.code}" if not self.code.startswith(self.group) else self.code


def _c(code: str, description: str, category: str, fix: str, group: str = "CO") -> Code:
    return Code(code=code, description=description, category=category, fix=fix, group=group)


_TABLE: List[Code] = [
    _c("4", "The procedure code does not match the modifier billed, or a modifier is required and missing.", "coding",
       "Check the code and modifier pairing in the current code book, then rebill with the right modifier."),
    _c("5", "The procedure code and the place of service do not agree.", "coding",
       "Confirm where the service happened and rebill with the correct place of service."),
    _c("6", "The procedure or revenue code does not fit the patient's age.", "coding",
       "Verify the date of birth on the claim, then confirm the code is age-appropriate."),
    _c("7", "The procedure or revenue code does not fit the patient's gender.", "coding",
       "Check the gender on the claim against the chart and the code's rules."),
    _c("8", "The procedure code does not fit the provider's specialty or type.", "coding",
       "Confirm the performing provider and their taxonomy; rebill under the right rendering provider."),
    _c("9", "The patient is in a hospice, so this service is the hospice's responsibility.", "eligibility",
       "Bill the hospice or confirm the hospice period has ended."),
    _c("10", "The diagnosis does not support the procedure billed.", "coding",
       "Review the chart for a supporting diagnosis and correct the diagnosis pointers."),
    _c("11", "The diagnosis does not fit the patient's age.", "coding",
       "Confirm the diagnosis is the right one for this patient's age."),
    _c("13", "The date of death is before the date of service.", "coding",
       "Correct the date of service or the date of death on the claim."),
    _c("14", "The date of birth is after the date of service.", "coding",
       "Correct the date of birth or the date of service."),
    _c("15", "The authorization number is missing, invalid, or does not apply to this service.", "authorization",
       "Find the auth on file, confirm its dates and units, and rebill with the right number."),
    _c("16", "The claim is missing information or has a billing error the payer needs to adjudicate.", "coding",
       "Read the payer remark for the exact field, fix it and resubmit."),
    _c("17", "The payer asked for information and did not get it, or the request exceeds its limits.", "documentation",
       "Send exactly what was requested, referencing the payer's request id."),
    _c("18", "The payer sees this as a duplicate of a claim already processed.", "duplicate",
       "Confirm the original's status; if this is a corrected claim, file it as a replacement, not a new claim."),
    _c("19", "The claim is for a work-related injury or illness.", "coordination",
       "Bill the workers' compensation carrier, or send the denial to the patient's employer for a dispute."),
    _c("20", "This payer does not cover the patient; the claim went to the wrong payer.", "eligibility",
       "Confirm the active payer for the date of service and rebill."),
    _c("22", "Another payer may be primary for this service under coordination of benefits.", "coordination",
       "Run eligibility again, confirm the COB order and rebill with the primary payer's EOB."),
    _c("23", "The payer wants the prior payer's adjudication, payments and adjustments on the claim.", "coordination",
       "Rebill with the primary payer's allowed amount, paid amount and adjustments."),
    _c("24", "Charges are covered under a capitation or managed care arrangement.", "contract",
       "Bill the capitated entity, not this payer."),
    _c("26", "The payer says these services may be covered by another plan.", "coordination",
       "Confirm the other coverage and bill it, or send proof of no other coverage."),
    _c("27", "The expense was incurred before the patient's coverage started.", "eligibility",
       "Confirm the coverage start date; if the service is earlier, bill the prior payer or the patient."),
    _c("28", "The expense was incurred after coverage ended.", "eligibility",
       "Confirm the termination date and bill the coverage that was active on the date of service."),
    _c("29", "The filing limit for this claim has expired.", "timely_filing",
       "Check for a payer exception (COB, retro eligibility, corrected claim) and file an appeal with proof of the delay."),
    _c("31", "The patient cannot be identified as this payer's member.", "eligibility",
       "Verify the member id, name spelling and date of birth, then rebill."),
    _c("32", "The payer's records show a different product for the patient on the date of service.", "eligibility",
       "Re-run eligibility for the date of service and bill the product that was active."),
    _c("33", "The payer's records show the patient is not insured for this service.", "eligibility",
       "Confirm the benefit and, if it should be covered, appeal with the plan document."),
    _c("39", "The service was denied when the authorization was requested.", "authorization",
       "Appeal the authorization decision, or bill the patient only if the notice was proper."),
    _c("40", "The payer does not agree this was emergency or urgent care.", "medical_necessity",
       "Appeal with the presenting symptoms and the emergency department note."),
    _c("45", "The charge is above the fee schedule, maximum allowable or contracted rate.", "contract",
       "This is normally a contractual write-off; confirm the contract rate before any patient billing."),
    _c("50", "The payer does not consider this service medically necessary.", "medical_necessity",
       "Appeal with the clinical note, the guideline the payer cited, and why the service met it."),
    _c("55", "The procedure code was not valid on the date of service.", "coding",
       "Check the code's effective dates and rebill with a valid code."),
    _c("56", "The procedure code billed does not match the service or the date billed.", "coding",
       "Reconcile the charge ticket with the code and correct it."),
    _c("57", "The date of onset of the illness is missing or invalid.", "coding",
       "Add the onset date to the claim."),
    _c("58", "The payer says the service was rendered in an inappropriate place of service.", "coding",
       "Confirm the site of service and rebill with the correct place of service."),
    _c("96", "The charge is not covered.", "eligibility",
       "Check the benefit document; if it is a covered benefit, appeal with the plan language."),
    _c("97", "The payer considers this service part of another service already paid.", "bundling",
       "Check NCCI edits and the modifier rules; appeal with documentation only when a modifier is justified."),
    _c("100", "Payment went to the patient or the responsible party, not the provider.", "other",
       "Check the assignment on file and request the payment be redirected."),
    _c("104", "The service is not covered under the patient's current benefit plan.", "eligibility",
       "Confirm the plan on the date of service; if the plan covers it, appeal with the benefit language."),
    _c("107", "A related or qualifying claim that this one depends on was not on the claim.", "coding",
       "Add the related claim or line the payer needs and resubmit."),
    _c("109", "This payer does not cover the claim; it belongs with a different payer or contractor.", "eligibility",
       "Identify the correct payer for the date of service and rebill."),
    _c("110", "The billing date is before the date of service.", "coding",
       "Correct the claim dates and resubmit."),
    _c("114", "The claim was submitted without the primary payer's information.", "coordination",
       "Add the primary payer's payment and adjudication detail, then rebill."),
    _c("119", "The benefit maximum for this period or occurrence has been reached.", "eligibility",
       "Confirm the benefit period and units used; appeal if the accumulation is wrong."),
    _c("125", "The claim has a submission or billing error.", "coding",
       "Read the payer remark for the field and correct it."),
    _c("128", "Newborn services are covered in the mother's claim.", "coding",
       "Bill the newborn's services under the mother's claim or the newborn's own policy as the payer requires."),
    _c("129", "The prior processing information on the claim looks wrong to the payer.", "coordination",
       "Re-key the prior payer's allowed, paid and adjustment amounts exactly as they appear on the EOB."),
    _c("136", "The payer says a required step was not taken in the required timeframe.", "authorization",
       "Identify the step the payer means (notification, referral, auth) and appeal with proof it happened."),
    _c("144", "The payment was adjusted for an incentive or preferred product program.", "contract",
       "Confirm the program terms; usually a contractual adjustment."),
    _c("146", "The diagnosis was not valid on the date of service.", "coding",
       "Check the diagnosis effective dates and correct it."),
    _c("150", "The payer says the documentation does not support the level of service billed.", "medical_necessity",
       "Appeal with the note, or review the level of service against the payer's criteria."),
    _c("151", "The payer says the documentation does not support this many services.", "medical_necessity",
       "Appeal with the units documented, or correct the units billed."),
    _c("152", "The payer says the documentation does not support this length of service.", "medical_necessity",
       "Appeal with the timed documentation, or correct the units."),
    _c("167", "The diagnosis on the claim is not covered.", "eligibility",
       "Check the payer's covered diagnosis list for this service and appeal if the diagnosis is a covered one."),
    _c("177", "The patient does not meet the payer's eligibility requirements, such as residency.", "eligibility",
       "Verify the member's eligibility detail with the payer and document what you were told."),
    _c("181", "The procedure code was not valid on the date of service.", "coding",
       "Check effective dates and rebill with the valid code."),
    _c("185", "More units or procedures were billed than the payer allows.", "coding",
       "Compare the units with the documentation and correct the claim."),
    _c("197", "Prior authorization, precertification or notification was absent.", "authorization",
       "Search for the auth or notification, then appeal with the reference number and dates."),
    _c("198", "The authorization exists but covers fewer services than were billed.", "authorization",
       "Request an auth extension for the extra units, or appeal with the clinical reason."),
    _c("199", "The revenue code was not valid on the date of service.", "coding",
       "Correct the revenue code and rebill."),
    _c("200", "The NDC number is missing.", "coding",
       "Add the NDC, unit of measure and quantity and resubmit."),
    _c("204", "The service or item is not covered under the patient's current benefit plan.", "eligibility",
       "Confirm the benefit; if it is covered, appeal with the plan language."),
    _c("234", "The payer does not pay this procedure separately.", "bundling",
       "Check the bundling rule and modifier options; appeal only with documentation that supports separate payment."),
    _c("236", "This procedure or modifier combination does not fit another one billed.", "bundling",
       "Review the code pair against NCCI and the payer's policy, then correct or appeal."),
    _c("237", "The payment was reduced by a legislative or regulatory limit.", "contract",
       "Usually a statutory adjustment; confirm before any patient billing."),
    _c("242", "The services were not provided by a network or primary care provider.", "eligibility",
       "Confirm the network status on the date of service and bill the correct provider or appeal."),
    _c("246", "A non-payable code was used as the primary procedure.", "coding",
       "Replace the code with a payable one that describes the service."),
    _c("247", "The referring provider is not eligible to refer the billed service.", "coding",
       "Confirm the referring provider's enrollment and NPI, then rebill."),
    _c("252", "The payer needs an attachment or other documentation to adjudicate.", "documentation",
       "Send the attachment the payer names, with the claim id on every page."),
    _c("253", "The payment was reduced by sequestration.", "contract",
       "Statutory reduction on Medicare claims; no appeal, and do not bill the patient for it."),
    _c("1", "The patient is responsible for this amount as a deductible.", "patient_responsibility",
       "Move the amount to patient responsibility and bill per policy.", "PR"),
    _c("2", "The patient is responsible for this amount as coinsurance.", "patient_responsibility",
       "Move the amount to patient responsibility and bill per policy.", "PR"),
    _c("3", "The patient is responsible for this amount as a copay.", "patient_responsibility",
       "Move the amount to patient responsibility and bill per policy.", "PR"),
    _c("96", "The charge is not covered, so the patient may be responsible.", "patient_responsibility",
       "Confirm the non-coverage notice was given before billing the patient.", "PR"),
    _c("204", "The service is not a benefit under the patient's plan.", "patient_responsibility",
       "Confirm the benefit exclusion and the notice, then bill per policy.", "PR"),
    _c("23", "Another payer's adjudication affects this claim.", "coordination",
       "Rebill with the other payer's EOB detail.", "OA"),
    _c("18", "The other payer sees this as a duplicate.", "duplicate",
       "Confirm the original claim's status before resubmitting.", "OA"),
    _c("109", "The claim was sent to a payer that does not cover it.", "eligibility",
       "Route the claim to the correct payer.", "OA"),
    _c("4", "The procedure code and modifier do not agree.", "coding",
       "Correct the modifier and rebill.", "OA"),
    _c("45", "The charge exceeds the allowable for this payer.", "contract",
       "Contractual adjustment; confirm before any patient billing.", "OA"),
]

CARC_TABLE: Dict[str, Code] = {code.label: code for code in _TABLE}


def lookup(code: str, group: str = "CO") -> Optional[Code]:
    """Find a code. Accepts '197', 'CO-197', 'co197' or 'CO197'."""
    text = (code or "").strip().upper().replace(" ", "")
    if not text:
        return None
    if "-" in text:
        return CARC_TABLE.get(text)
    # A glued prefix, as in "CO197" or "pr1".
    for prefix in ("CO", "PR", "OA", "PI"):
        rest = text[len(prefix):]
        if text.startswith(prefix) and rest and rest.isdigit():
            found = CARC_TABLE.get(f"{prefix}-{rest}")
            if found is not None:
                return found
    for prefix in (group.upper(), "CO", "PR", "OA"):
        found = CARC_TABLE.get(f"{prefix}-{text}")
        if found is not None:
            return found
    return None


def all_codes() -> List[Code]:
    return sorted(CARC_TABLE.values(), key=lambda item: (item.group, int(item.code)))


def categories() -> Iterable[str]:
    return CATEGORIES
