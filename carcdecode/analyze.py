"""Read a denial list, decode its codes, and group the work."""

from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import codes as carc
from . import rarc as rarc_codes
from .codes import Code

REQUIRED_COLUMNS = ("carc",)
KNOWN_COLUMNS = ("claim_id", "payer", "carc", "rarc", "amount", "owner", "note")

SEPARATORS = (";", "/", "|")


class DenialsError(ValueError):
    """Raised when the denial list cannot be read."""


def split_codes(value: str) -> List[str]:
    """Split a cell holding one or more codes: 'CO-197;N575' or '197'."""
    text = (value or "").strip()
    if not text:
        return []
    for separator in SEPARATORS:
        text = text.replace(separator, ",")
    return [part.strip() for part in text.split(",") if part.strip()]


def parse_amount(value: str) -> float:
    text = (value or "").strip().replace(",", "").replace("$", "")
    if not text:
        return 0.0
    if text.startswith("(") and text.endswith(")"):
        text = "-" + text[1:-1]
    return float(text)


@dataclass
class Denial:
    claim_id: str
    payer: str
    amount: float
    owner: str
    note: str
    carc_raw: str
    carc: Optional[Code]
    rarcs: List[Code] = field(default_factory=list)
    unknown: List[str] = field(default_factory=list)

    @property
    def category(self) -> str:
        if self.carc is not None:
            return self.carc.category
        if self.rarcs:
            return self.rarcs[0].category
        return "other"

    @property
    def headline(self) -> str:
        if self.carc is not None:
            return self.carc.description
        if self.rarcs:
            return self.rarcs[0].description
        return "Code not in the table: " + (self.carc_raw or "(blank)")

    @property
    def fix(self) -> str:
        if self.carc is not None:
            return self.carc.fix
        if self.rarcs:
            return self.rarcs[0].fix
        return "Read the payer's remark and add the code to the table once you know what it means."

    @property
    def known(self) -> bool:
        return self.carc is not None or bool(self.rarcs)


@dataclass
class Report:
    denials: List[Denial] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)

    def by_category(self) -> List[Tuple[str, int, float]]:
        counts: Counter = Counter()
        amounts: Dict[str, float] = {}
        for item in self.denials:
            counts[item.category] += 1
            amounts[item.category] = amounts.get(item.category, 0.0) + item.amount
        return sorted(
            ((name, counts[name], amounts.get(name, 0.0)) for name in counts),
            key=lambda row: (-row[2], -row[1], row[0]),
        )

    def by_code(self) -> List[Tuple[str, int, float]]:
        counts: Counter = Counter()
        amounts: Dict[str, float] = {}
        for item in self.denials:
            key = item.carc.label if item.carc else (item.carc_raw or "(blank)")
            counts[key] += 1
            amounts[key] = amounts.get(key, 0.0) + item.amount
        return sorted(
            ((name, counts[name], amounts.get(name, 0.0)) for name in counts),
            key=lambda row: (-row[1], -row[2], row[0]),
        )

    def by_payer(self) -> List[Tuple[str, int, float]]:
        counts: Counter = Counter()
        amounts: Dict[str, float] = {}
        for item in self.denials:
            name = item.payer or "(blank)"
            counts[name] += 1
            amounts[name] = amounts.get(name, 0.0) + item.amount
        return sorted(
            ((name, counts[name], amounts.get(name, 0.0)) for name in counts),
            key=lambda row: (-row[2], row[0]),
        )

    def unknown_codes(self) -> List[Tuple[str, int]]:
        counts: Counter = Counter()
        for item in self.denials:
            for code in item.unknown:
                counts[code] += 1
        return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))

    def total_amount(self) -> float:
        return sum(item.amount for item in self.denials)

    def decoded_share(self) -> float:
        if not self.denials:
            return 1.0
        known = sum(1 for item in self.denials if item.known)
        return known / len(self.denials)

    def sorted_denials(self) -> List[Denial]:
        return sorted(
            self.denials,
            key=lambda item: (-item.amount, item.payer, item.claim_id),
        )


def read_rows(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise DenialsError(f"{path} is empty")
        fields = [name.strip().lower() for name in reader.fieldnames]
        missing = [name for name in REQUIRED_COLUMNS if name not in fields]
        if missing:
            raise DenialsError(
                f"{path} is missing column(s): {', '.join(missing)}. "
                f"Needed at least: carc. Useful: {', '.join(KNOWN_COLUMNS)}"
            )
        rows = []
        for raw in reader:
            row = {(key or "").strip().lower(): (value or "") for key, value in raw.items()}
            if not any(value.strip() for value in row.values()):
                continue
            rows.append(row)
        return rows


def decode_row(row: Dict[str, str], index: int) -> Denial:
    claim_id = (row.get("claim_id") or "").strip() or f"row {index}"
    payer = (row.get("payer") or "").strip()
    owner = (row.get("owner") or "").strip()
    note = (row.get("note") or "").strip()
    carc_raw = (row.get("carc") or "").strip()

    try:
        amount = parse_amount(row.get("amount", ""))
    except ValueError as exc:
        raise DenialsError(f"{claim_id}: amount is not a number: {row.get('amount')!r}") from exc

    decoded_carc: Optional[Code] = None
    rarcs: List[Code] = []
    unknown: List[str] = []

    # A cell can hold several codes, and people paste remark codes into the
    # carc column often enough that both tables get a look at every part.
    for part in split_codes(carc_raw):
        found = carc.lookup(part)
        if found is not None:
            if decoded_carc is None:
                decoded_carc = found
            continue
        found_remark = rarc_codes.lookup(part)
        if found_remark is not None:
            rarcs.append(found_remark)
        else:
            unknown.append(part)

    for part in split_codes(row.get("rarc", "")):
        found_remark = rarc_codes.lookup(part)
        if found_remark is None:
            unknown.append(part)
        else:
            rarcs.append(found_remark)

    return Denial(
        claim_id=claim_id,
        payer=payer,
        amount=amount,
        owner=owner,
        note=note,
        carc_raw=carc_raw,
        carc=decoded_carc,
        rarcs=rarcs,
        unknown=unknown,
    )


def build_report(rows: Sequence[Dict[str, str]]) -> Report:
    report = Report()
    for index, row in enumerate(rows, start=1):
        try:
            report.denials.append(decode_row(row, index))
        except DenialsError as exc:
            report.problems.append(str(exc))
    return report
