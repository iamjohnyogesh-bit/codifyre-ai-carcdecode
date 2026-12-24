"""RARC (remittance advice remark code) table.

Remark codes carry the detail a CARC leaves out: which field is wrong, what
document the payer wants, why the medical policy said no. Same caveat as the
CARC table: this is a working paraphrase for operations teams, and payers add
their own policy on top of it.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .codes import CATEGORIES, Code

_TABLE: List[Code] = [
    Code("N30", "The patient is not eligible for this service.", "eligibility",
         "Re-run eligibility for the date of service and confirm the benefit.", "RARC"),
    Code("N54", "The claim was filed incorrectly; it belongs with a different payer or contractor.", "eligibility",
         "Confirm the correct payer for the date of service and rebill.", "RARC"),
    Code("N56", "The procedure code billed does not match the service billed.", "coding",
         "Reconcile the charge with the code and correct it.", "RARC"),
    Code("N95", "This provider type or structure does not perform this procedure.", "coding",
         "Check the performing provider's enrollment and specialty against the code.", "RARC"),
    Code("N115", "The amount is the patient's deductible.", "patient_responsibility",
         "Move the amount to patient responsibility.", "RARC"),
    Code("N130", "The payer says to read the plan benefit document for the restriction on this service.", "eligibility",
         "Pull the plan language the payer cites and check whether the service is a covered benefit.", "RARC"),
    Code("N265", "The ordering provider's identifier is missing, incomplete or invalid.", "coding",
         "Add the ordering provider's NPI and name, then resubmit.", "RARC"),
    Code("N290", "The rendering provider's identifier is missing, incomplete or invalid.", "coding",
         "Add the rendering provider's NPI and resubmit.", "RARC"),
    Code("N362", "The days or units billed exceed the payer's maximum.", "coding",
         "Compare the units with the documentation and correct the claim.", "RARC"),
    Code("N386", "The decision was based on a National Coverage Determination.", "medical_necessity",
         "Read the NCD the payer cites; appeal only if the record meets its criteria.", "RARC"),
    Code("N479", "The explanation of benefits from the other payer is missing.", "coordination",
         "Attach the primary payer's EOB and resubmit.", "RARC"),
    Code("N522", "The payer sees this as a duplicate of a claim already processed or crossing over.", "duplicate",
         "Check the original claim's status before resubmitting.", "RARC"),
    Code("N575", "The authorization number was not found.", "authorization",
         "Confirm the auth number and its dates with the payer, then rebill or appeal.", "RARC"),
    Code("N657", "The payer says this should be billed with a different code.", "coding",
         "Check the code the payer's policy points to and rebill.", "RARC"),
    Code("N706", "The date of the current illness or injury is missing or invalid.", "coding",
         "Add the onset date to the claim.", "RARC"),
    Code("M62", "The treatment authorization is missing.", "authorization",
         "Locate the auth or notification and resubmit with the reference number.", "RARC"),
    Code("M127", "The patient's medical record for this service is missing.", "documentation",
         "Send the record the payer requested, with the claim id on every page.", "RARC"),
    Code("MA04", "The secondary payment cannot be considered without the primary payer's identity and payment detail.", "coordination",
         "Rebill with the primary payer's name, allowed, paid and adjustment amounts.", "RARC"),
    Code("MA130", "The claim is incomplete or invalid, and the payer is not offering appeal rights on it.", "coding",
         "Fix the claim and file it as a new claim, not an appeal.", "RARC"),
    Code("N4", "The service requires a qualifying hospital stay or a related service that is not on the claim.", "coding",
         "Add the qualifying service or confirm the stay, then rebill.", "RARC"),
    Code("N19", "The procedure code is missing or invalid for this date of service.", "coding",
         "Check the code's effective dates and rebill.", "RARC"),
    Code("N20", "The service was not paid because the patient is covered by a Medicare Advantage plan.", "eligibility",
         "Bill the Medicare Advantage plan instead.", "RARC"),
    Code("N70", "The claim was returned because the payer's records show a different member identifier.", "eligibility",
         "Confirm the member id and rebill.", "RARC"),
    Code("N381", "The payer added this remark as an alert; no action is needed on the claim.", "other",
         "No action; keep it for the audit trail.", "RARC"),
    Code("N517", "The claim was resubmitted and the payer is treating this copy as a duplicate.", "duplicate",
         "Work the original claim; do not resubmit again.", "RARC"),
    Code("N570", "The payer's medical policy requires a specific diagnosis for this service.", "medical_necessity",
         "Compare the diagnosis against the payer's policy list and correct or appeal.", "RARC"),
    Code("N640", "The payer needs the NDC for this drug.", "coding",
         "Add the NDC, quantity and unit of measure.", "RARC"),
    Code("N702", "The payer needs a narrative description of the service.", "documentation",
         "Send the narrative the payer asks for with the claim id.", "RARC"),
    Code("N705", "The payer needs the units of service on the claim.", "coding",
         "Add or correct the units.", "RARC"),
    Code("M15", "The payer needs a separate claim for this service.", "coding",
         "Split the service onto its own claim as the payer's policy requires.", "RARC"),
]

RARC_TABLE: Dict[str, Code] = {code.code: code for code in _TABLE}

for _code in RARC_TABLE.values():
    if _code.category not in CATEGORIES:
        raise ValueError(f"{_code.code}: unknown category {_code.category!r}")


def lookup(code: str) -> Optional[Code]:
    """Find a remark code. Accepts 'N130', 'n130' or 'N-130'."""
    text = (code or "").strip().upper().replace(" ", "").replace("-", "")
    if not text:
        return None
    return RARC_TABLE.get(text)


def all_codes() -> List[Code]:
    return sorted(RARC_TABLE.values(), key=lambda item: item.code)
