"""Post-survey public version of the site: removes every mention of the survey.

    NO_SURVEY=1 python scripts/build_site.py && python scripts/public_mode.py
    -> output/site_public/  (review, then copy into docs/ when CHRIS is ready to share)
"""
from pathlib import Path
import re, sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import OUTPUT  # noqa: E402

D = OUTPUT / "site_public"
# order matters: longer phrases first
TEXT = [
    ("It is part of the Center's <b>Geography of Industrialized Housing</b> research and the sampling frame for a national survey of modular housing manufacturers.",
     "It is part of the Center's <b>Geography of Industrialized Housing</b> research."),
    ("The list opens on the factories eligible for the Center's national survey of modular housing manufacturers; use the <b>Survey</b> filter to switch to not-eligible or all records, including",
     "The list opens on the modular factories; use the <b>Show</b> filter to switch to other records or all records, including"),
    ("compiled as the sampling frame for a CHRIS survey of modular housing manufacturers. The map shows factories that are eligible for the survey;",
     "compiled by the Center for Housing Research and Innovative Solutions. The map shows the modular housing factories;"),
    ("Names, emails and phone numbers of company staff are kept in a private working file used only to send the survey. Survey responses are confidential and will be reported only in aggregate.",
     "Names, emails and phone numbers of company staff are not part of the public database."),
    ("<h3>Eligible factory</h3><p>A U.S. plant", "<h3>Modular factory</h3><p>A U.S. plant"),
    ("None of these are eligible; expand a row to see why.", "None of these count as modular factories; expand a row to see why."),
    ('<label for="fe">Survey</label>', '<label for="fe">Show</label>'),
    (">Eligible factories</option>", ">Modular factories</option>"),
    ('>Not eligible</option>', '>Other records</option>'),
    ("Survey-eligible modular factories", "Modular housing factories"),
    ("<h2>Who is eligible</h2>", "<h2>What counts as a modular factory</h2>"),
    ("survey-eligible factories", "modular housing factories"),
    ("states with an eligible factory", "states with a factory"),
    ("eligible factories that build multifamily", "factories that build multifamily"),
    ("Download eligible factories (CSV)", "Download modular factories (CSV)"),
    ('"Why not eligible"', '"Why not included"'), ("Why not eligible", "Why not included"),
    ('"not-eligible records"', '"other records"'), ('"eligible factories"', '"modular factories"'),
    (" eligible factory isn't", " factory isn't"), (" eligible factories aren't", " factories aren't"),
    ('["eligible","Survey"]', '["eligible","Included"]'), ('["Survey","eligible"]', '["Included","eligible"]'),
]
VALUES = [('"Not eligible"', '"Not included"'), ('"Eligible"', '"Included"')]
for f in sorted(D.glob("*.html")):
    h = f.read_text()
    for a, b in TEXT + VALUES:
        h = h.replace(a, b)
    f.write_text(h)
    left = re.findall(r"[^<>\"]{0,40}\b(?:[Ss]urvey|eligib)[^<>\"]{0,40}", h)
    print(f.name, "remaining mentions:", len(left), left[:4])
for c in (D / "data").glob("*.csv"):
    t = c.read_text().replace(",Not eligible,", ",Not included,").replace(",Eligible,", ",Included,").replace(",eligible,", ",included,")
    t = t.replace("Why not eligible", "Why not included")
    c.write_text(t)
