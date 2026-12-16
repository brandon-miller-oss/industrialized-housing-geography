"""Build the public, read-only factory database web page (for GitHub Pages).

    python scripts/build_site.py   # -> output/site/index.html (map), database.html, about.html

index.html is the CHRIS-styled map (chris-map.html is a copy for old links; map.html redirects to it).

Reads the committed, contact-free CSVs in data/processed/factory_db/ and writes ONE
self-contained HTML file with the data embedded. Nothing personal goes in: no emails,
phone numbers, contact names, verification notes or outreach status.
"""
import json
import os
import sys
from pathlib import Path

import re
from collections import defaultdict

import pandas as pd
import zipcodes

sys.path.insert(0, str(Path(__file__).resolve().parent))
from albers import project  # noqa: E402
from common import OUTPUT, PROCESSED, ROOT  # noqa: E402

DB = PROCESSED / "factory_db"
TEMPLATE = Path(__file__).resolve().parent / "database_template.html"
MAP_TEMPLATE = Path(__file__).resolve().parent / "map_template.html"
MAP = ROOT / "data" / "reference" / "us_map_albers.json"
STATES = ROOT / "data" / "reference" / "us_states_albers.json"
ABOUT_TEMPLATE = Path(__file__).resolve().parent / "about_template.html"
CHRIS_TEMPLATE = Path(__file__).resolve().parent / "chris_map_template.html"
PUBLIC_COLS = ["id", "kind", "name", "aka", "street", "city", "state", "zip", "web", "build", "seg", "code",
               "active", "eligible", "why", "source"]

_CITY = None

# ---- shared page chrome (CHRIS / du.edu styling) ----
HEAD = """<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
:root{--crimson:#BA0C2F;--ink:#000;--text:#525252;--link:#375060;--gray:#F4F4F4;--dark:#18171E;--line:#D1D1D2;--bg:#FEFEFE}
*{box-sizing:border-box}
body{margin:0;font-family:"neue-haas-unica","Neue Haas Unica","Inter","Helvetica Neue",Helvetica,Arial,sans-serif;color:var(--text);background:var(--bg);font-size:18px;line-height:1.5}
a{color:var(--link);font-weight:500}
.wrap{max-width:1200px;margin:0 auto}
main{padding:36px 22px 50px}
.util{background:#000;color:#fff;font-size:13px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;display:flex;justify-content:space-between;align-items:stretch}
.util span{padding:14px 18px}.util .r{background:var(--crimson)}
.sechead{border-bottom:1px solid var(--line);background:#fff}
.sechead .wrap{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px 24px;padding:12px 22px}
.mark{display:flex;flex-direction:column;line-height:1.15;color:#000;text-decoration:none}.mark small{font-size:13px;font-weight:500}.mark b{font-size:18px;font-weight:700}
nav.site{display:flex;flex-wrap:wrap;gap:4px}
nav.site a{color:#000;font-size:15px;font-weight:700;text-decoration:none;padding:10px 14px;border-bottom:3px solid transparent}
nav.site a:hover{color:var(--crimson)}nav.site a.on{border-bottom-color:var(--crimson);color:var(--crimson)}
h1{color:#000;font-weight:800;font-size:38px;line-height:1.1;margin:0 0 22px}
.rule{width:80px;height:8px;background:var(--crimson);margin:0 0 28px}
h2{color:#000;font-weight:700;font-size:28px;line-height:1.2;margin:40px 0 18px}
h3{color:#000;font-weight:700;font-size:17px;margin:0 0 10px;letter-spacing:.02em;text-transform:uppercase}
p{margin:0 0 18px}.lead{max-width:860px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:2px;margin:26px 0 30px;background:var(--line)}
.stat{background:var(--gray);padding:22px 22px 18px}.stat b{display:block;color:#000;font-size:40px;font-weight:800;line-height:1}
.stat span{display:block;margin-top:8px;font-size:15px}
.controls label{display:block;font-size:13px;font-weight:700;color:#000;text-transform:uppercase;letter-spacing:.04em;margin-bottom:6px}
select{font:inherit;font-size:16px;width:100%;padding:10px 12px;border:1px solid var(--line);border-radius:0;background:#fff;color:#000}
.btn{font:inherit;font-size:16px;font-weight:700;border:0;border-radius:0;background:var(--crimson);color:#fff;padding:14px 20px;cursor:pointer;text-decoration:none;display:inline-block}
.btn:hover{background:#8E0A24}.btn.ghost{background:#000}.btn.ghost:hover{background:#333}
a.btn{color:#fff}
footer{background:var(--dark);color:#fff;margin-top:40px}footer .wrap{padding:26px 22px;font-size:14px;line-height:1.6}footer a{color:#fff}
body.embed .util,body.embed .sechead,body.embed footer{display:none}body.embed main{padding:16px}
@media (max-width:700px){h1{font-size:30px}.util{font-size:11px}.util span{padding:10px 12px}nav.site a{padding:8px 10px;font-size:14px}}
</style>"""

PAGES = [("index.html", "Map"), ("database.html", "Factory database"), ("about.html", "About the data")]


def nav(active):
    links = "".join(f'<a href="{h}"{" class=on aria-current=page" if h == active else ""}>{t}</a>' for h, t in PAGES)
    return ('<div class="util"><span>University of Denver</span><span class="r">Center for Housing Research and Innovative Solutions</span></div>\n'
            '<div class="sechead"><div class="wrap"><a class="mark" href="index.html"><small>Center for</small><b>Housing Research and Innovative Solutions</b></a>'
            f'<nav class="site" aria-label="Site">{links}</nav></div></div>')


FOOT = ('<footer><div class="wrap"><b>Geography of Industrialized Housing</b> · Center for Housing Research and Innovative Solutions (CHRIS), University of Denver<br>'
        'Map and database created and maintained by Brandon Miller, Graduate Research Associate · <a href="mailto:Brandon.miller65@du.edu">Brandon.miller65@du.edu</a>'
        ' · <a href="index.html">Map</a> · <a href="database.html">Factory database</a> · <a href="about.html">About the data</a></div></footer>')


def chrome(html, active):
    return html.replace("__HEAD__", HEAD).replace("__NAV__", nav(active)).replace("__FOOT__", FOOT)


# ---- public "why not eligible" note (short, no contacts, no internal process details) ----
_PH = re.compile(r"\(?\b\d{3}\)?[\s.-]?\d{3}[\s.-]\d{4}\b")
_EM = re.compile(r"\S+@\S+")
_INTERNAL = re.compile(r"email|bounc|phone|website|directory|listing|search|check whether|still on|registr|\blist\b|unverified|confirm|outdated", re.I)
def _pub_ids(t):
    t = re.sub(r"\b(?:Factories|Leads|Candidates_to_Verify|Builders_Deployers)\s+(?=[FCXB]-\d)", "record ", t)
    t = re.sub(r"\bF-0*(\d+)", r"M\1", t)
    return re.sub(r"\b([CXB])-0*(\d+)", r"\1\2", t)

def clean_reason(t, name=""):
    """Short public reason: first clause of the internal match note, minus process details."""
    t = str(t or "")
    if re.search(r"no plant found|no factory found", t, re.I):
        return "No factory found under this name."
    t = re.sub(r"[;,]?\s*(copied|moved) to Excluded [CX]-\d+(; not (a survey candidate|eligible))?", "", t, flags=re.I)
    t = re.sub(r"\s*\((best guess|sources? unverified)[^)]*\)", "", t, flags=re.I)
    t = re.sub(r"\s*\([^)]*\bcase\b[^)]*\)", "", t)
    t = re.sub(r"\s+per [A-Z][\w]*( and [A-Z][\w]*)?( \([^)]*\))?", "", t)
    t = re.sub(r"Google AI search:?\s*", "", t)
    t = re.sub(r"\s*\(?\b\d{1,2}/\d{1,2}(/\d{4})?\)?:?", "", t)
    t = re.sub(r"^(OUT OF SCOPE|CLOSED|NOT A FIT|NOT A FACTORY)\b\s*[-–:]?\s*", "", t, flags=re.I)
    clauses = [c.strip(" .") for c in t.split(";") if c.strip(" .") and not _INTERNAL.search(c)]
    if not clauses:
        return ""
    t = clauses[0]
    # drop a leading "Company name –"
    m = re.match(r"^([^–]{2,60}?)\s+–\s+(.+)$", t)
    if m and name and m.group(1).split()[0].lower().strip(",.") in name.lower():
        t = m.group(2)
    t = _pub_ids(_EM.sub("", _PH.sub("", t)))
    t = re.sub(r"\s{2,}", " ", t).strip(" ;,–-")
    if len(t) > 110:
        t = t[:110].rsplit(" ", 1)[0].rstrip(",;–-") + "…"
    return (t[0].upper() + t[1:] + ("" if t.endswith((".", "…", ")")) else ".")) if t else ""

def rule_reason(r, kind, closed):
    seg, code, build = r.get("Residential_Type", ""), r.get("Regulatory_Basis", ""), r.get("Build_Method", "")
    if kind == "Builder":
        return "Builder or dealer – doesn't run its own factory."
    if closed:
        return "No longer operating."
    if r.get("Outreach_Status", "") == "Declined – do not contact":
        return "Not included in the survey list."
    if build == "Panelized-Only":
        return "Builds panels, not complete modules."
    if code == "HUD-Code" or seg == "MH-Only":
        return "HUD-code manufactured homes only."
    if seg == "Commercial-Only":
        return "Commercial or other non-housing buildings only."
    if r.get("Row_Status", "") == "Non-US":
        return "Outside the U.S."
    return "Not residential modular homes (e.g., tiny homes on wheels, park models, kits)."


# public labels (internal terms stay in the workbook)
KIND_LABEL = {"Candidate": "Being verified", "Builder": "Builder", "Out of scope": "Other"}
ELIG_LABEL = {"Check": "Being verified"}


def locate_ll(r):
    """Map position from the workbook's Latitude/Longitude (Census street geocode or ZIP/city center), if present."""
    try:
        lat, lon = float(r.get("Latitude", "")), float(r.get("Longitude", ""))
    except (TypeError, ValueError):
        return None
    xy = project(lat, lon)
    return [round(xy[0], 1), round(xy[1], 1)] if xy else None


def locate(zip_code, city, state):
    """Map position (x, y on the 975x610 Albers USA map) from the ZIP, else the city's ZIP centroid."""
    global _CITY
    z = re.sub(r"\D", "", str(zip_code))[:5]
    ll = None
    if len(z) >= 4:
        m = zipcodes.matching(z.zfill(5))
        if m:
            ll = (float(m[0]["lat"]), float(m[0]["long"]))
    if ll is None and city and state:
        if _CITY is None:
            _CITY = defaultdict(list)
            for row in zipcodes.list_all():
                _CITY[(row["city"].upper(), row["state"])].append((float(row["lat"]), float(row["long"])))
        pts = _CITY.get((city.strip().upper(), state.strip()))
        if pts:
            ll = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
    xy = project(*ll) if ll else None
    return [round(xy[0], 1), round(xy[1], 1)] if xy else None

BUILD = {"Volumetric": "Volumetric", "Volumetric + Panelized": "Volumetric + panels",
         "Panelized-Only": "Panelized only", "Likely Panelized - verify": "Likely panelized",
         "Unknown": "Unknown"}
SEG = {"SF-Only": "Single-family", "MF-Only": "Multifamily", "SF-and-MF": "SF + MF",
       "Mixed-Modular-and-MH": "SF (modular + HUD)", "MH-Only": "HUD only",
       "Commercial-Only": "Commercial only", "Unknown": "Unknown"}
CODE = {"IRC-Modular": "State code (IRC)", "HUD-Code": "HUD code",
        "IRC-Modular; HUD-Code": "IRC + HUD", "Unknown": "Unknown"}


def rows(fname, kind):
    df = pd.read_csv(DB / fname, dtype=str).fillna("")
    out, src = [], []
    for _, r in df.iterrows():
        name = r.get("Company Name", "")
        if not name or "(DUPLICATE" in name.upper():
            continue
        # factory rows that are not plant records (offices, dealers moved to Builders_Deployers, duplicates) – 12/15/2026: Record_Status column
        if kind == "Factory" and ("(NOT A FACTORY" in name.upper() or r.get("Record_Status", "").strip()):
            continue
        # candidates already moved to Factories or Builders_Deployers are listed there, not twice
        pm = r.get("Possible_Match_In_Database", "")
        if kind == "Candidate" and (pm.startswith(("Added to Factories", "Added to Manufacturers")) or "copied to Builders_Deployers" in pm):
            continue
        if r.get("US_Based", "") == "NO":
            continue
        closed = "(CLOSED)" in name.upper() or r.get("Active", "") == "NO"
        dup = kind == "Candidate" and (r.get("Stage", "") == "Duplicate" or r.get("Outreach_Status", "") == "Duplicate")
        if dup:
            continue  # duplicates of a listed factory are kept in the workbook only, not published
        out.append({
            # closed candidates are not "to verify" any more: list them as Closed
            # verified candidates leave the "to verify" list: Closed, or Out of scope (panelized/commercial/not a fit)
            "id": r["row_id"], "kind": "Duplicate" if dup else ("Closed" if closed else "Out of scope" if (r.get("Row_Status", "") == "Out of Scope" or r.get("Outreach_Status", "") == "Not a fit" or r.get("Residential_Type", "") == "Commercial-Only") else kind) if kind == "Candidate" else kind,
            "name": name.replace(" (CLOSED)", ""),
            "aka": r.get("Factory Name / Formerly Known As", ""),
            "street": r.get("Street Address", ""), "city": r.get("City", ""),
            "state": r.get("State", ""), "zip": r.get("Zip", ""),
            "web": r.get("Website", ""),
            "build": BUILD.get(r.get("Build_Method", ""), r.get("Build_Method", "")),
            "seg": SEG.get(r.get("Residential_Type", ""), r.get("Residential_Type", "")),
            "code": CODE.get(r.get("Regulatory_Basis", ""), r.get("Regulatory_Basis", "")),
            "active": "Closed" if closed else {"YES": "Active", "UNKNOWN": "Unknown"}.get(r.get("Active", ""), "Unknown"),
            # candidates have no Survey_Eligible formula; show out-of-scope / closed ones as Not eligible
            "eligible": r.get("Survey_Eligible", "") or ("Not eligible" if dup or closed or r.get("Row_Status", "") in ("Out of Scope", "Non-US") or r.get("Outreach_Status", "") == "Not a fit" or r.get("Residential_Type", "") == "Commercial-Only" else "Check" if kind == "Candidate" else ""),
            "source": r.get("Source", ""),
            "xy": locate_ll(r) or locate(r.get("Zip", ""), r.get("City", ""), r.get("State", "")),
        })
        src.append(r)
    for d, r in zip(out, src):
        # after the survey (public-only build): a declined survey no longer matters – list the factory as included
        if os.environ.get("NO_SURVEY") and kind == "Factory" and r.get("Outreach_Status", "") == "Declined – do not contact":
            d["eligible"] = "Eligible"
        if d["eligible"] in ("Eligible",) and kind == "Factory":
            d["why"] = ""
        else:
            why = clean_reason(r.get("Possible_Match_In_Database", ""), d["name"]) if kind == "Candidate" else ""
            if d["kind"] == "Duplicate" and not why:
                why = "Duplicate of another record."
            if len(why) < 12 or (d["kind"] == "Duplicate" and "uplicate" not in why):
                why = rule_reason(r, kind, d["active"] == "Closed")
            d["why"] = why
    ov_f = ROOT / "data" / "reference" / "public_reasons.csv"  # hand-written short reasons (override the automatic ones)
    ov = dict(pd.read_csv(ov_f, dtype=str)[["id", "reason"]].values) if ov_f.exists() else {}
    for d in out:
        if d["id"] in ov and d.get("why"):
            d["why"] = ov[d["id"]]
        d["kind"] = KIND_LABEL.get(d["kind"], d["kind"])
        d["eligible"] = ELIG_LABEL.get(d["eligible"], d["eligible"])
        if kind == "Builder":
            d["eligible"] = "Not eligible"  # builders/deployers are not factories, so never survey-eligible
        d.pop("review", None)  # internal data-review flag: not published
    return out


def main():
    data = rows("manufacturers.csv", "Factory") + rows("candidates_to_verify.csv", "Candidate") \
        + rows("builders_deployers.csv", "Builder")
    log = pd.read_csv(DB / "change_log.csv", dtype=str)
    dest = OUTPUT / ("site_public" if os.environ.get("NO_SURVEY") else "site")
    dest.mkdir(parents=True, exist_ok=True)

    usmap = json.loads(MAP.read_text())
    states = json.loads(STATES.read_text()) if STATES.exists() else {}
    hold_f = MAP.parent / "map_hold.csv"
    hold = set(pd.read_csv(hold_f, dtype=str)["row_id"]) if hold_f.exists() else set()
    all_eligible = [d for d in data if d["kind"] == "Factory" and d["eligible"] == "Eligible" and d["active"] != "Closed"]
    mapped = [d for d in all_eligible if d["id"] not in hold]
    # ONE set of headline numbers, shared by every page
    meta = {"updated": pd.read_csv(PROCESSED / "plants_modular.csv", dtype=str)["export_date"].max(),
            "edits": int(len(log)),
            "eligible": len(all_eligible),
            "states": len({d["state"] for d in all_eligible if d["state"]}),
            "mf": sum(1 for d in all_eligible if d["seg"] in ("Multifamily", "SF + MF"))}

    def embed(template, obj, active):
        payload = json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")
        return chrome(template.read_text(), active).replace("__DATA__", payload)

    # index.html: the map (home page); chris-map.html kept as a copy so old links and embeds work
    mapobj = {"rows": mapped, "meta": meta, "map": {"land": usmap["land"], "borders": usmap["borders"], "states": states}}
    home = embed(CHRIS_TEMPLATE, mapobj, "index.html")
    (dest / "index.html").write_text(home)
    (dest / "chris-map.html").write_text(home)
    # map.html retired: forward old links (keeps ?embed=1)
    (dest / "map.html").write_text('<!doctype html><meta charset="utf-8"><title>Moved</title>'
                                   '<script>location.replace("index.html"+location.search+location.hash)</script>'
                                   '<meta http-equiv="refresh" content="0; url=index.html"><a href="index.html">The map has moved here.</a>')
    # database.html: searchable list (eligible factories by default; all records behind a switch)
    table = [{k: v for k, v in d.items() if k != "xy"} for d in data]
    names = {k: v.get("n", k) for k, v in states.items()}
    (dest / "database.html").write_text(embed(TEMPLATE, {"rows": table, "meta": meta, "stateNames": names}, "database.html"))

    # public downloads (no contacts)
    (dest / "data").mkdir(exist_ok=True)
    pd.DataFrame(table)[PUBLIC_COLS].to_csv(dest / "data" / "factory_database_public.csv", index=False)
    pd.DataFrame([{k: d.get(k, "") for k in PUBLIC_COLS} for d in all_eligible]).to_csv(
        dest / "data" / "eligible_factories.csv", index=False)
    if ABOUT_TEMPLATE.exists():
        stats = {"eligible": meta["eligible"], "rows": len(data), "states": meta["states"],
                 "updated": meta["updated"], "edits": meta["edits"]}
        html = chrome(ABOUT_TEMPLATE.read_text(), "about.html")
        for k, v in stats.items():
            html = html.replace("{{" + k + "}}", str(v))
        (dest / "about.html").write_text(html)
    print(f"eligible {meta['eligible']} in {meta['states']} states ({len(mapped)} on the map, {sum(1 for d in mapped if d['xy'])} placed); "
          f"database.html {len(data)} records -> {dest}")


if __name__ == "__main__":
    main()
