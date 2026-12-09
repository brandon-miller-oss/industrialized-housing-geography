"""Fail if personal contact details appear in public files.

    python scripts/privacy_check.py [paths...]     # default: docs/ and data/processed/

Checks every .html/.csv/.md/.json file for:
  * email addresses other than the allowed public address(es)
  * names of private contacts (EXTRA_PRIVATE_NAMES in export_factory_db.py, plus names in
    data/private/contacts.csv when that file exists locally)
Exit code 1 if anything is found, so it can gate a commit or a GitHub Action.
"""
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from export_factory_db import EXTRA_PRIVATE_NAMES, NOT_NAMES  # noqa: E402

ALLOWED_EMAILS = {"brandon.miller65@du.edu"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
SKIP_NAMES = {"Damon", "Libby"}  # single words that also occur as place/company names
# words that mark a phrase as a company, product or job title rather than a person
BIZ = re.compile(r"(?i)\b(build|system|home|custom|modular|structure|manufactur|construct|group|company|industr|"
                 r"inc|llc|corp|sales|office|plant|factory|develop|design|housing|cabin|steel|fab|made|leader|"
                 r"engineer|operation|executive|president|manager|director|project|marketing|state|county|city|desert)")


def private_names():
    names = {n for n in EXTRA_PRIVATE_NAMES if " " in n and n not in SKIP_NAMES}
    f = ROOT / "data" / "private" / "contacts.csv"
    if f.exists():
        for v in pd.read_csv(f, dtype=str)["contact_name"].dropna():
            for m in re.finditer(r"\b([A-Z][a-z]+ [A-Z][a-z]+(?:-[A-Z][a-z]+)?)\b", v):
                n = m.group(1)
                if n.split()[0] not in NOT_NAMES and not BIZ.search(n):
                    names.add(n)
    return names


def rel(f):
    try:
        return f.resolve().relative_to(ROOT)
    except ValueError:
        return f


def main(paths):
    names = private_names()
    name_re = re.compile(r"\b(?:" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r")\b")
    problems = []
    for base in paths:
        base = Path(base)
        files = [base] if base.is_file() else [p for p in base.rglob("*") if p.suffix in (".html", ".csv", ".md", ".json")]
        for f in files:
            text = f.read_text(errors="ignore")
            for e in set(EMAIL.findall(text)):
                if e.lower() not in ALLOWED_EMAILS and not re.search(r"\.(png|jpe?g|gif|svg|webp)$", e, re.I):
                    problems.append(f"{rel(f)}: email {e}")
            for n in set(name_re.findall(text)):
                problems.append(f"{rel(f)}: name {n}")
    if problems:
        print("PRIVACY CHECK FAILED")
        print("\n".join(sorted(problems)[:200]))
        sys.exit(1)
    print(f"Privacy check passed ({len(names)} private names, {len(paths)} paths).")


if __name__ == "__main__":
    main(sys.argv[1:] or [str(ROOT / "docs"), str(ROOT / "data" / "processed")])
