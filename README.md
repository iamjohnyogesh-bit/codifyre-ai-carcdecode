# carcdecode

**Every denial code, in English, with the money attached.**

A denial list goes in. Out comes what each payer is actually saying, which work bucket it belongs to, the usual first move, and how many dollars sit behind each code. Terminal, JSON, CSV, or a single-file dashboard.

Built by **Codifyre AI**. Python 3.9+, standard library only.

---

## Why

A remittance with CO-197, N575 and MA130 on it is not information, it is a puzzle with money on it. Denial teams learn the codes by osmosis and then lose the knowledge when someone leaves. carcdecode writes the translation down: 79 claim adjustment codes and 30 remark codes, each with a plain-English reading, a category, and the first move that usually works.

## Quickstart

```bash
git clone https://github.com/iamjohnyogesh-bit/codifyre-ai-carcdecode.git
cd codifyre-ai-carcdecode

python3 examples/make_example.py
python3 -m carcdecode examples/denials.csv
```

```
carcdecode 1.0.0
20 denials, $25,555.50 at stake, 100% decoded

category                    denials         amount
--------------------------------------------------
Coding and data                   6      $6,570.50
Authorization                     3      $5,470.00
Eligibility and coverage          3      $4,370.00
Medical necessity                 2      $3,200.00
Duplicate                         1      $2,075.00
Coordination of benefits          1      $1,400.00
Timely filing                     1      $1,120.00
Patient responsibility            1        $510.00
Bundling and NCCI                 1        $480.00
Contract and fee schedule         1        $360.00

top codes (6 of 16)
  CO-197       3 denials     $5,470.00  Prior authorization, precertification or notification was absent.
  CO-16        3 denials     $5,115.00  The claim is missing information or has a billing error the payer needs to adjudicate.
  CO-50        1 denial      $2,310.00  The payer does not consider this service medically necessary.
  CO-96        1 denial      $2,240.00  The charge is not covered.
  CO-18        1 denial      $2,075.00  The payer sees this as a duplicate of a claim already processed.
  CO-22        1 denial      $1,400.00  Another payer may be primary for this service under coordination of benefits.
```

Dashboard, one self-contained file, light by default with a dark toggle:

```bash
python3 -m carcdecode examples/denials.csv --html report.html
```

Explain one code without a file:

```bash
python3 -m carcdecode --code CO-197
python3 -m carcdecode --list-codes | head -20
```

## The denial list

Only `carc` is required.

| column | required | meaning |
| --- | --- | --- |
| `carc` | yes | one or more codes: `CO-197`, `197`, `CO-16;N265` |
| `claim_id` | no | your claim or denial id |
| `payer` | no | payer name |
| `amount` | no | dollars at stake; commas and `$` are fine, `(500.00)` reads as negative |
| `rarc` | no | remark codes, `N575` or several separated by `;` |
| `owner` | no | who is working it |
| `note` | no | free text, carried through |

A cell can hold several codes separated by `;`, `,`, `/` or `|`. A remark code pasted into the `carc` column still decodes: both tables get a look at every part, so a messy export does not turn into a wall of unknowns.

## What you get

- **Work by category**: authorization, eligibility, coding, medical necessity, timely filing, duplicate, bundling, coordination, patient responsibility, contract, documentation, other. Counts and dollars, biggest bucket first.
- **Codes by volume**: how often each code appears and what it costs you, with the plain-English meaning next to it.
- **Denial by denial**: claim, payer, code, meaning, amount, owner.
- **Codes not in the table**: listed separately and still counted, so an unknown code never silently disappears from the totals. `--strict` turns that into exit 1 for CI.

## Options

```
carcdecode DENIALS.csv
  --format text|json|csv
  --html PATH          also write the dashboard
  --top N              codes in the text summary (default 10)
  --strict             exit 1 if any code is not in the table
  --quiet              no stdout (pair with --html)
  --code CO-197        explain one code and exit
  --list-codes         print the whole table and exit
  --version
```

Exit codes: `0` fine, `1` unknown codes with `--strict` (or `--code` on a code that is not in the table), `2` bad input.

Nightly, so a new payer code shows up the day it appears:

```bash
python3 -m carcdecode denials.csv --strict --quiet --html denials.html
```

## Adding codes

Two files, one shape:

```python
Code("N575", "The authorization number was not found.", "authorization",
     "Confirm the auth number and its dates with the payer, then rebill or appeal.", "RARC")
```

CARC codes live in `carcdecode/codes.py`, remark codes in `carcdecode/rarc.py`. The category must be one of the names in `CATEGORIES`, and the tests check that every entry has a description, a fix and a valid category, so a half-finished entry fails the suite instead of shipping.

## What it does not do

The descriptions are a working paraphrase for operations teams, not the official X12 wording, and payers layer their own policy on top of a code. CO-197 from one payer can mean something narrower than CO-197 from another. Use this to stop guessing what a code means and to sort the work; read the payer's remark and policy before you appeal or write anything off.

## Layout

```
carcdecode/
  codes.py     79 claim adjustment codes with meaning, category and fix
  rarc.py      30 remark codes, same shape
  analyze.py   CSV in, decoded denials and rollups out
  render.py    text, JSON, CSV, single-file HTML dashboard
  cli.py       the command line
tests/         84 tests
examples/      make_example.py writes the sample denial list
```

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

84 tests: table integrity, every lookup form (`197`, `co197`, `CO-197`, `N-130`), multi-code cells, remark codes in the wrong column, unknown-code handling, the rollups, every renderer, HTML escaping, and the CLI including each exit code.

## License

MIT, Copyright (c) 2026 Yogesh Ramasubbu.
