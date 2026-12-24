"""Write the sample denial list used in the README.

Run from the repo root:

    python3 examples/make_example.py
"""

from __future__ import annotations

import csv
import datetime as dt
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

# claim_id, payer, days ago, amount, carc, rarc, owner
ROWS = [
    ("CLM-51021", "Aetna", 12, "1,840.00", "CO-197", "N575", "Priya"),
    ("CLM-51024", "Aetna", 15, "620.00", "CO-16", "N265", "Priya"),
    ("CLM-51031", "UnitedHealthcare", 9, "2,310.00", "CO-50", "", "Arun"),
    ("CLM-51036", "UnitedHealthcare", 21, "480.00", "CO-97", "", "Arun"),
    ("CLM-51042", "UnitedHealthcare", 6, "1,120.00", "CO-29", "", "Arun"),
    ("CLM-51047", "Cigna", 18, "940.00", "CO-27", "", "Karthik"),
    ("CLM-51053", "Cigna", 11, "275.50", "CO-11", "", "Karthik"),
    ("CLM-51058", "Cigna", 4, "1,650.00", "CO-197", "M62", "Karthik"),
    ("CLM-51061", "Blue Shield", 25, "3,420.00", "CO-16", "MA130", "Meera"),
    ("CLM-51067", "Blue Shield", 8, "510.00", "PR-1", "", "Meera"),
    ("CLM-51072", "Blue Shield", 14, "2,075.00", "CO-18", "N522", "Meera"),
    ("CLM-51078", "Medicaid", 30, "1,190.00", "CO-109", "", "Priya"),
    ("CLM-51083", "Medicaid", 17, "360.00", "CO-45", "", "Priya"),
    ("CLM-51088", "Medicaid", 5, "890.00", "CO-151", "", "Priya"),
    ("CLM-51094", "Aetna", 22, "1,400.00", "CO-22", "N479", "Priya"),
    ("CLM-51101", "Cigna", 3, "725.00", "CO-56", "", "Karthik"),
    ("CLM-51107", "Blue Shield", 19, "1,980.00", "CO-197", "", "Meera"),
    ("CLM-51112", "UnitedHealthcare", 13, "455.00", "CO-181", "", "Arun"),
    ("CLM-51118", "Medicaid", 27, "2,240.00", "CO-96", "", "Priya"),
    ("CLM-51123", "Aetna", 10, "1,075.00", "CO-16;N290", "", "Priya"),
]


def main() -> None:
    today = dt.date.today()
    with (HERE / "denials.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["claim_id", "payer", "denial_date", "amount", "carc", "rarc", "owner"])
        for claim_id, payer, days_ago, amount, carc_code, rarc_code, owner in ROWS:
            writer.writerow([
                claim_id,
                payer,
                (today - dt.timedelta(days=days_ago)).isoformat(),
                amount,
                carc_code,
                rarc_code,
                owner,
            ])
    print(f"wrote {HERE / 'denials.csv'} ({len(ROWS)} denials)")


if __name__ == "__main__":
    main()
