"""Render the decoded denial report as text, JSON, CSV or a single-file dashboard."""

from __future__ import annotations

import csv
import datetime as dt
import html
import io
import json
from typing import Dict, List, Optional, Sequence

from . import __version__
from .analyze import Report
from .codes import CATEGORY_LABEL

THEME_CSS = """/* ---- Codifyre AI · craft pass ---------------------------------------------
   Light-first craft layer. Off-white canvas, flat white surfaces with no
   border and no shadow (separation is the surface step alone), one accent,
   Geist type with tracking that tightens as size grows, a 4/8/16/24/32/48
   spacing rhythm, pill controls, tabular numerals, visible focus.
   Codifyre name, logo and data stay as they are; only the craft changes.
   Appended after each dashboard's own CSS so it wins on equal specificity.
   -------------------------------------------------------------------------- */
:root{
  color-scheme:light;
  --canvas:#f6f6f4; --surface:#ffffff; --fill:#f0f0ee;
  --text:#0e0e0e; --secondary:#6b6b6b; --border:#e4e4e2;
  --accent:#fece00; --accent-ink:#0e0e0e; --accent-soft:rgba(254,206,0,.18);
  --ok:#1a7f37; --warn:#9a6700; --bad:#c02b1d;
  /* aliases: the dashboard CSS and markup already speak these names */
  --bg:var(--canvas); --panel:var(--surface); --panel2:var(--fill); --panel-2:var(--fill);
  --border-subtle:var(--border); --muted:var(--secondary);
  --high:#c02b1d; --medium:#9a6700; --low:#6b6b6b;
  --brand:var(--accent); --brand-2:var(--accent);
  --radius-card:24px; --radius-pill:999px; --radius-sm:12px;
  --space-1:4px; --space-2:8px; --space-3:16px; --space-4:24px; --space-5:32px; --space-6:48px;
  --shadow:none;
  --font-sans:"Geist",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  --font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}
body.dark{
  color-scheme:dark;
  --canvas:#0e0e0e; --surface:#161616; --fill:#1e1e1c;
  --text:#f6f6f4; --secondary:#9b9b96; --border:#2a2a28;
  --accent:#fece00; --accent-ink:#0e0e0e; --accent-soft:rgba(254,206,0,.2);
  --ok:#5fbf7a; --warn:#e0b341; --bad:#f2726a;
  --high:#f2726a; --medium:#e0b341; --low:#9b9b96;
  --shadow:none;
}
html,body{background:var(--canvas);}
body{
  font-family:var(--font-sans); font-size:16px; line-height:24px; letter-spacing:-.16px;
  color:var(--text); -webkit-font-smoothing:antialiased; text-rendering:optimizeLegibility;
  transition:background-color .2s ease,color .2s ease;
}
.wrap{max-width:1200px; margin:0 auto; padding:0 20px 96px;}
/* top bar: one hairline, generous air */
.topbar{display:flex; align-items:center; gap:12px; padding:28px 0 24px; border-bottom:1px solid var(--border); margin-bottom:48px;}
.brand{gap:12px;}
.logo{width:36px; height:36px; border-radius:12px; background:var(--accent); color:var(--accent-ink);
  font-size:16px; font-weight:600; letter-spacing:-.03em; box-shadow:none;}
.brand-name{font-size:16px; line-height:24px; font-weight:500; letter-spacing:-.03em;}
.brand-sub{font-size:13px; line-height:20px; color:var(--secondary); letter-spacing:-.13px;}
/* controls: pill, quiet hover, visible focus */
.toggle,.btn,button.toggle{
  border:1px solid var(--border); background:var(--surface); color:var(--text);
  border-radius:var(--radius-pill); padding:8px 16px; font-size:14px; line-height:20px;
  font-weight:500; letter-spacing:-.14px; font-family:inherit; cursor:pointer;
  transition:background-color .18s ease,border-color .18s ease,color .18s ease;
}
.toggle:hover,.btn:hover{background:var(--fill); border-color:var(--border);}
:focus-visible{outline:2px solid var(--accent); outline-offset:2px; border-radius:12px;}
/* display and section type: weight 500, tracking tightens with size */
h1{font-size:clamp(2rem,4.4vw,3.25rem); line-height:1.05; font-weight:500; letter-spacing:-.04em; margin:0 0 12px;}
.sub{color:var(--secondary); font-size:16px; line-height:24px; letter-spacing:-.16px; margin:0 0 32px; font-variant-numeric:tabular-nums;}
section{margin-bottom:48px;}
section>h2,section h2{font-size:1.5rem; line-height:1.15; font-weight:500; letter-spacing:-.03em;
  text-transform:none; color:var(--text); margin:0 0 20px;}
h3{font-size:17px; line-height:24px; font-weight:500; letter-spacing:-.03em;}
a{color:inherit; text-decoration:underline; text-underline-offset:3px; text-decoration-thickness:1px;
  text-decoration-color:var(--border);}
a:hover{text-decoration-color:var(--text);}
/* stat cards: flat white on off-white, no border, no shadow */
.grid{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; margin-bottom:48px;}
@media (max-width:900px){.grid{grid-template-columns:repeat(2,minmax(0,1fr));}}
.card,.panel,.group,.issue,.day,.stat{
  background:var(--surface); border:none; border-radius:var(--radius-card); box-shadow:none;
}
.card{padding:24px 24px 22px;}
.card .k{font-size:11px; line-height:16px; font-weight:600; text-transform:uppercase; letter-spacing:.09em; color:var(--secondary);}
.card .v{font-size:2rem; line-height:1.1; font-weight:500; letter-spacing:-.03em; margin:12px 0 4px; font-variant-numeric:tabular-nums;}
.card .n{font-size:13px; line-height:20px; color:var(--secondary); letter-spacing:-.13px; overflow-wrap:anywhere;}
/* panels */
.panel{overflow:hidden; margin-bottom:16px;}
.panel h3{margin:0; padding:20px 24px; background:transparent; border-bottom:1px solid var(--border);
  display:flex; gap:12px; align-items:center; flex-wrap:wrap;}
.panel h3 .muted{color:var(--secondary); font-weight:400; font-size:13px; line-height:20px; letter-spacing:-.13px;}
/* tables: hairline rows, tabular figures, no vertical rules */
table{width:100%; border-collapse:collapse; font-size:14px; line-height:22px;}
th,td{text-align:left; padding:12px 24px; border-bottom:1px solid var(--border); white-space:nowrap;
  font-variant-numeric:tabular-nums;}
th{background:transparent; color:var(--secondary); font-size:11px; line-height:16px; font-weight:600;
  text-transform:uppercase; letter-spacing:.09em; border-bottom:1px solid var(--border);}
tbody tr{transition:background-color .15s ease;}
tbody tr:hover td{background:var(--fill);}
tbody tr:last-child td{border-bottom:none;}
.mono,code,pre{font-family:var(--font-mono);}
td.mono{font-size:13px; letter-spacing:-.1px;}
.note{padding:12px 24px; color:var(--secondary); font-size:13px; line-height:20px; letter-spacing:-.13px;
  border-top:1px solid var(--border);}
.panel>.note:first-child{border-top:none;}
.sample{border-top:1px solid var(--border);}
/* pills */
.tag,.badge,.chip{display:inline-flex; align-items:center; height:22px; padding:0 10px;
  border-radius:var(--radius-pill); border:none; background:var(--fill); color:var(--text);
  font-size:11px; line-height:16px; font-weight:500; letter-spacing:.02em; text-transform:none;}
.tag.pk{background:var(--accent); color:var(--accent-ink); font-weight:600; letter-spacing:.04em;}
.badge.high{background:rgba(192,43,29,.12); color:var(--high);}
.badge.medium{background:rgba(154,103,0,.12); color:var(--medium);}
.badge.low{background:var(--fill); color:var(--secondary);}
.chip{background:var(--fill); color:var(--text);}
.null{color:var(--secondary); font-style:normal;}
.scroll{overflow-x:auto;}
.track,.bar,.meter{border-radius:var(--radius-pill); background:var(--fill); overflow:hidden;}
.track>i,.bar>i,.meter>i{border-radius:var(--radius-pill);}
footer{border-top:1px solid var(--border); color:var(--secondary); font-size:13px; line-height:20px;
  letter-spacing:-.13px; padding-top:24px; margin-top:8px;}
.empty,.empty-state{color:var(--secondary); padding:24px;}
@media (max-width:640px){
  .wrap{padding:0 16px 64px;}
  .topbar{padding:20px 0 16px; margin-bottom:32px;}
  .grid{grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; margin-bottom:32px;}
  .card{padding:20px; border-radius:20px;}
  .card .v{font-size:1.65rem; margin:8px 0 2px;}
  .panel{border-radius:20px;}
  .panel h3{padding:16px;}
  th,td{padding:10px 16px;}
  .note{padding:10px 16px;}
  section{margin-bottom:32px;}
}
@media (prefers-reduced-motion:reduce){*{transition:none !important; animation:none !important;}}"""

DASH_CSS = """
*{box-sizing:border-box}
body{margin:0}
.wrap{max-width:1200px;margin:0 auto;padding:0 20px 96px}
.topbar{display:flex;align-items:center;gap:12px;padding:28px 0 24px;border-bottom:1px solid var(--border);margin-bottom:48px}
.brand{display:flex;align-items:center;gap:12px}
.logo{width:36px;height:36px;border-radius:12px;background:var(--accent);color:var(--accent-ink);display:flex;align-items:center;justify-content:center;font-size:16px;font-weight:600;letter-spacing:-.03em}
.brand-name{font-size:16px;line-height:24px;font-weight:500;letter-spacing:-.03em}
.brand-sub{font-size:13px;line-height:20px;color:var(--secondary);letter-spacing:-.13px}
.spacer{flex:1}
.toggle{border:1px solid var(--border);background:var(--surface);color:var(--text);border-radius:var(--radius-pill);padding:8px 16px;font-size:14px;line-height:20px;font-weight:500;font-family:inherit;cursor:pointer;letter-spacing:-.14px}
.toggle:hover{background:var(--fill)}
h1{font-size:clamp(2rem,4.4vw,3.25rem);line-height:1.05;font-weight:500;letter-spacing:-.04em;margin:0 0 12px}
.sub{color:var(--secondary);font-size:16px;line-height:24px;margin:0 0 32px;font-variant-numeric:tabular-nums}
section{margin-bottom:48px}
section h2{font-size:1.5rem;line-height:1.15;font-weight:500;letter-spacing:-.03em;margin:0 0 20px;display:flex;align-items:center;gap:12px}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-bottom:48px}
@media (max-width:900px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.card{background:var(--surface);border-radius:var(--radius-card);padding:24px 24px 22px}
.card .k{font-size:11px;line-height:16px;font-weight:600;text-transform:uppercase;letter-spacing:.09em;color:var(--secondary)}
.card .v{font-size:2rem;line-height:1.1;font-weight:500;letter-spacing:-.03em;margin:12px 0 4px;font-variant-numeric:tabular-nums}
.card .n{font-size:13px;line-height:20px;color:var(--secondary);letter-spacing:-.13px}
.panel{background:var(--surface);border-radius:var(--radius-card);overflow:hidden;margin-bottom:16px}
.panel h3{margin:0;padding:20px 24px;border-bottom:1px solid var(--border);display:flex;gap:12px;align-items:center;flex-wrap:wrap;font-size:17px;font-weight:500;letter-spacing:-.03em}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px;line-height:22px}
th,td{text-align:left;padding:12px 24px;border-bottom:1px solid var(--border);white-space:nowrap;font-variant-numeric:tabular-nums}
th{color:var(--secondary);font-size:11px;line-height:16px;font-weight:600;text-transform:uppercase;letter-spacing:.09em}
tbody tr:hover td{background:var(--fill)}
tbody tr:last-child td{border-bottom:none}
td.num{text-align:right}
td.cellwrap{white-space:normal;min-width:320px;max-width:520px;line-height:21px}
.mono{font-family:var(--font-mono);font-size:13px}
.tag{display:inline-flex;align-items:center;height:22px;padding:0 10px;border-radius:var(--radius-pill);background:var(--fill);color:var(--text);font-size:11px;line-height:16px;font-weight:500}
.track{height:6px;border-radius:var(--radius-pill);background:var(--fill);overflow:hidden;min-width:120px}
.track>i{display:block;height:6px;border-radius:var(--radius-pill);background:var(--accent)}
.note{padding:12px 24px;color:var(--secondary);font-size:13px;line-height:20px;border-top:1px solid var(--border)}
.panel>.note:first-child{border-top:none}
.pill{display:inline-flex;align-items:center;height:22px;padding:0 10px;border-radius:var(--radius-pill);background:var(--fill);color:var(--text);font-size:11px;line-height:16px;font-weight:500}
footer{border-top:1px solid var(--border);color:var(--secondary);font-size:13px;line-height:20px;padding-top:24px;margin-top:8px}
@media (max-width:640px){
  .wrap{padding:0 16px 64px}.topbar{padding:20px 0 16px;margin-bottom:32px}
  .grid{gap:12px;margin-bottom:32px}.card{padding:20px;border-radius:20px}
  .card .v{font-size:1.65rem;margin:8px 0 2px}.panel{border-radius:20px}
  .panel h3{padding:16px}th,td{padding:10px 16px}.note{padding:10px 16px}
}
@media (prefers-reduced-motion:reduce){*{transition:none !important}}
"""

DASH_JS = """
(function(){var KEY='codifyre-carcdecode-theme';var btn=document.getElementById('theme-toggle');
try{if(window.localStorage.getItem(KEY)==='dark'){document.body.classList.add('dark');}}catch(e){}
function label(){btn.textContent=document.body.classList.contains('dark')?'Light mode':'Dark mode';}
label();
btn.addEventListener('click',function(){var dark=document.body.classList.toggle('dark');
try{window.localStorage.setItem(KEY,dark?'dark':'light');}catch(e){}label();});})();
"""


def _esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def money(value: float) -> str:
    return f"${value:,.2f}"


def label(category: str) -> str:
    return CATEGORY_LABEL.get(category, category.replace("_", " ").title())


def render_text(report: Report, top: int = 10) -> str:
    lines = [f"carcdecode {__version__}"]
    lines.append(
        f"{len(report.denials)} denials, {money(report.total_amount())} at stake, "
        f"{report.decoded_share() * 100:.0f}% decoded"
    )
    if report.denials:
        lines.append("")
        lines.append(f"{'category':<26} {'denials':>8} {'amount':>14}")
        lines.append("-" * 50)
        for name, count, amount in report.by_category():
            lines.append(f"{label(name):<26} {count:>8} {money(amount):>14}")

        lines.append("")
        lines.append(f"top codes ({min(top, len(report.by_code()))} of {len(report.by_code())})")
        for code, count, amount in report.by_code()[:top]:
            noun = "denial" if count == 1 else "denials"
            lines.append(f"  {code:<10} {count:>3} {noun:<8} {money(amount):>12}  {_meaning(report, code)}")

    unknown = report.unknown_codes()
    if unknown:
        lines.append("")
        lines.append(f"codes not in the table ({len(unknown)})")
        for code, count in unknown:
            lines.append(f"  {code:<10} {count} denial(s)")

    if report.problems:
        lines.append("")
        lines.append(f"problems ({len(report.problems)})")
        for problem in report.problems:
            lines.append(f"  {problem}")
    return "\n".join(lines)


def _meaning(report: Report, code: str) -> str:
    for item in report.denials:
        if item.carc is not None and item.carc.label == code:
            return item.carc.description
    for item in report.denials:
        for remark in item.rarcs:
            if remark.code == code:
                return remark.description
    return "not in the table"


def render_json(report: Report) -> str:
    payload = {
        "tool": "carcdecode",
        "version": __version__,
        "totals": {
            "denials": len(report.denials),
            "amount": round(report.total_amount(), 2),
            "decoded_share": round(report.decoded_share(), 4),
        },
        "by_category": [
            {"category": name, "label": label(name), "denials": count, "amount": round(amount, 2)}
            for name, count, amount in report.by_category()
        ],
        "by_code": [
            {"code": code, "denials": count, "amount": round(amount, 2), "meaning": _meaning(report, code)}
            for code, count, amount in report.by_code()
        ],
        "by_payer": [
            {"payer": name, "denials": count, "amount": round(amount, 2)}
            for name, count, amount in report.by_payer()
        ],
        "denials": [
            {
                "claim_id": item.claim_id,
                "payer": item.payer,
                "amount": round(item.amount, 2),
                "owner": item.owner,
                "carc": item.carc.label if item.carc else (item.carc_raw or None),
                "category": item.category,
                "meaning": item.headline,
                "fix": item.fix,
                "rarc": [remark.code for remark in item.rarcs],
                "unknown": list(item.unknown),
            }
            for item in report.sorted_denials()
        ],
        "unknown_codes": [{"code": code, "denials": count} for code, count in report.unknown_codes()],
        "problems": list(report.problems),
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def render_csv(report: Report) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow([
        "claim_id", "payer", "amount", "owner", "carc", "category",
        "meaning", "fix", "rarc", "unknown",
    ])
    for item in report.sorted_denials():
        writer.writerow([
            item.claim_id,
            item.payer,
            f"{item.amount:.2f}",
            item.owner,
            item.carc.label if item.carc else item.carc_raw,
            item.category,
            item.headline,
            item.fix,
            ";".join(remark.code for remark in item.rarcs),
            ";".join(item.unknown),
        ])
    return buffer.getvalue()


def _table(headers: Sequence[str], rows: Sequence[Sequence[str]], empty: str,
           numeric: Sequence[int] = (), wrapped: Sequence[int] = ()) -> str:
    if not rows:
        return f'<div class="note">{_esc(empty)}</div>'
    head = "".join(f"<th>{_esc(name)}</th>" for name in headers)
    body = []
    for row in rows:
        cells = []
        for index, cell in enumerate(row):
            classes = []
            if index in numeric:
                classes.append("num")
            if index in wrapped:
                classes.append("cellwrap")
            attr = f' class="{" ".join(classes)}"' if classes else ""
            cells.append(f"<td{attr}>{cell}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (
        '<div class="scroll"><table><thead><tr>' + head + "</tr></thead><tbody>"
        + "".join(body) + "</tbody></table></div>"
    )


def build_html(report: Report, source: str = "", generated_at: Optional[dt.datetime] = None) -> str:
    """Self-contained dashboard: light by default, dark with a toggle."""
    stamp = generated_at or dt.datetime.now()
    by_category = report.by_category()
    top_category = by_category[0] if by_category else ("other", 0, 0.0)
    unknown = report.unknown_codes()

    cards = [
        ("Denials", str(len(report.denials)), f"{money(report.total_amount())} at stake"),
        ("Biggest bucket", label(top_category[0]),
         f"{top_category[1]} denials, {money(top_category[2])}"),
        ("Decoded", f"{report.decoded_share() * 100:.0f}%",
         f"{len(unknown)} code(s) not in the table"),
        ("Categories in play", str(len(by_category)), "work types on the list"),
    ]
    card_html = "".join(
        '<div class="card"><div class="k">' + _esc(k) + '</div><div class="v">' + _esc(v)
        + '</div><div class="n">' + _esc(n) + "</div></div>"
        for k, v, n in cards
    )

    peak = max((amount for _, _, amount in by_category), default=0.0) or 1.0
    category_rows = []
    for name, count, amount in by_category:
        width = max(2.0, round(amount / peak * 100, 1))
        bar = f'<div class="track"><i style="width:{width}%"></i></div>'
        category_rows.append([
            _esc(label(name)), _esc(str(count)), _esc(money(amount)), bar,
        ])
    category_panel = (
        '<div class="panel"><h3>Work by category<span class="tag">'
        + _esc(str(len(category_rows))) + "</span></h3>"
        + _table(["category", "denials", "amount", "share"], category_rows,
                 "No denials in the file.", numeric=(2,))
        + "</div>"
    )

    code_rows = []
    for code, count, amount in report.by_code():
        code_rows.append([
            f'<span class="mono">{_esc(code)}</span>',
            _esc(_meaning(report, code)),
            _esc(str(count)),
            _esc(money(amount)),
        ])
    code_panel = (
        '<div class="panel"><h3>Codes by volume<span class="tag">'
        + _esc(str(len(code_rows))) + "</span></h3>"
        + _table(["code", "what the payer is saying", "denials", "amount"], code_rows,
                 "No codes decoded yet.", numeric=(3,), wrapped=(1,))
        + "</div>"
    )

    detail_rows = []
    for item in report.sorted_denials():
        detail_rows.append([
            f'<span class="mono">{_esc(item.claim_id)}</span>',
            _esc(item.payer or "-"),
            f'<span class="mono">{_esc(item.carc.label if item.carc else item.carc_raw or "-")}</span>',
            _esc(item.headline),
            _esc(money(item.amount)),
            _esc(item.owner or "-"),
        ])
    detail_panel = (
        '<div class="panel"><h3>Denial by denial<span class="tag">'
        + _esc(str(len(detail_rows))) + "</span></h3>"
        + _table(["claim", "payer", "code", "what it means", "amount", "owner"], detail_rows,
                 "No denials in the file.", numeric=(4,), wrapped=(3,))
        + "</div>"
    )

    unknown_panel = ""
    if unknown:
        rows = [[f'<span class="mono">{_esc(code)}</span>', _esc(str(count))]
                for code, count in unknown]
        unknown_panel = (
            '<section><h2>Codes not in the table<span class="tag">'
            + _esc(str(len(unknown))) + "</span></h2><div class=\"panel\">"
            + _table(["code", "denials"], rows, "Every code decoded.", numeric=(1,))
            + '<div class="note">Add these to carcdecode/codes.py or carcdecode/rarc.py once you '
            "know what your payer means by them. They still count in the totals above.</div></div></section>"
        )

    problem_panel = ""
    if report.problems:
        items = "".join('<div class="note">' + _esc(problem) + "</div>" for problem in report.problems)
        problem_panel = (
            '<section><h2>Rows that could not be read<span class="tag">'
            + _esc(str(len(report.problems))) + '</span></h2><div class="panel">' + items + "</div></section>"
        )

    head = (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="color-scheme" content="light dark">\n'
        "<title>carcdecode - denial codes in plain English</title>\n"
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400..800&display=swap" rel="stylesheet">\n'
        "<style>" + THEME_CSS + DASH_CSS + "</style>\n</head>\n<body>\n"
    )
    body = (
        '<div class="wrap">'
        '<div class="topbar"><div class="brand"><div class="logo">C</div>'
        '<div><div class="brand-name">Codifyre AI</div>'
        '<div class="brand-sub">carcdecode ' + _esc(__version__) + "</div></div></div>"
        '<div class="spacer"></div>'
        '<button class="toggle" id="theme-toggle" type="button">Dark mode</button></div>'
        "<h1>What the payer is saying</h1>"
        '<p class="sub">' + (_esc(source) + " &middot; " if source else "") + "generated "
        + _esc(stamp.strftime("%Y-%m-%d %H:%M")) + "</p>"
        '<div class="grid">' + card_html + "</div>"
        "<section><h2>Where the work is</h2>" + category_panel + code_panel + "</section>"
        "<section><h2>Denial by denial</h2>" + detail_panel + "</section>"
        + unknown_panel
        + problem_panel
        + "<footer>Built by Codifyre AI &middot; carcdecode " + _esc(__version__)
        + " &middot; MIT licensed &middot; paraphrased for operations, not the official code list.</footer>"
        "</div>"
    )
    return head + body + "\n<script>" + DASH_JS + "</script>\n</body>\n</html>\n"
