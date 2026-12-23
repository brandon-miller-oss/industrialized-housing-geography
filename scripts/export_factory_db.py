"""Export the factory database workbook to version-controlled CSVs.

    python scripts/export_factory_db.py data/private/ResidentialModular_Factory_Database_<date>.xlsx  (v2 layout, 12/09/2026 onward)

The Excel workbook stays the working copy (it has formulas, notes and contacts).
This script splits it into:

  data/processed/factory_db/<tab>.csv   one CSV per tab, contact fields removed (committed)
  data/processed/plants_modular.csv     master plant table used by the other scripts (committed)
  data/private/contacts.csv             emails, named contacts, survey contacts (git-ignored)
  data/private/outreach_log.csv         outreach status and notes per row (git-ignored)

Run it after every workbook update, then commit the CSVs. The workbook must have been
recalculated (opened and saved in Excel, or run through LibreOffice) so formula
columns such as Row_Status and Survey_Eligible have values.
"""
import datetime as dt
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PROCESSED, ROOT, load_states  # noqa: E402

PRIVATE = ROOT / "data" / "private"
OUT = PROCESSED / "factory_db"

# v2 workbook (12/09/2026): permanent IDs in column A, headers on row 1.
# output file -> (sheet, filter on the ID prefix or Registry, public row-id prefix)
TABS = {
    "manufacturers.csv": ("Factories", "F-", "M"),
    "candidates_to_verify.csv": ("Leads", "C-", "C"),
    "excluded.csv": ("Leads", "X-", "X"),
    "builders_deployers.csv": ("Builders_Deployers", "B-", "B"),
    "state_registry_co.csv": ("State_Registries", "CO", "R"),
    "state_registry_mt.csv": ("State_Registries", "MT", "RMT"),
    "state_registry_mi.csv": ("State_Registries", "MI", "RMI"),
    "state_registry_ga.csv": ("State_Registries", "GA", "RGA"),
    "state_registry_ut.csv": ("State_Registries", "UT", "RUT"),
    "state_registry_nj.csv": ("State_Registries", "NJ", "RNJ"),
    "state_registry_pa.csv": ("State_Registries", "PA", "RPA"),
    "state_registry_me.csv": ("State_Registries", "ME", "RME"),
    "state_registry_wi.csv": ("State_Registries", "WI", "RWI"),
    "state_registry_iibc.csv": ("State_Registries", "IIBC", "RIIBC"),
    "change_log.csv": ("Change_Log", None, "L"),
}
# formula columns were renamed in v2; map them back so the rest of the pipeline is unchanged
RENAME = {"Survey_Contact (from Contacts)": "Survey_Contact / Contact",
          "Last_Outreach (from Outreach_Log)": "Outreach_Date",
          "Latest_Outreach_Entry (from Outreach_Log)": "Outreach_Notes (latest)"}
# Columns that hold personal contact details; they go to data/private only.
# first words that look like names but are not people (company/place words)
NOT_NAMES = {"Zero", "Inside", "Vice", "General", "Sales", "Survey", "Wrong", "Director", "Chief", "Main", "Office", "Not", "Company", "Plant"}
# contacts named only in notes (not in a contact column)
EXTRA_PRIVATE_NAMES = [
    'Talo Gutierrez', 'Julien Jalbert', 'Caroline Pryor', 'Bruce Bingaman', 'Merrick Macomber', 'Howard Scott', 'Andy Miller', 'Nathan D. Young', 'Thatcher Butcher', 'Peter Seltenright', 'Bentley Zhao', 'Thomas M. Saltsgiver', 'Jill Duncan', 'Deborah Casper-Stone', 'Ellis Zimmerman', 'Mary Jane Fitzcharles', 'Ryan Rupp', 'Leland Ulrich', 'David Peters', 'Michael Harden', 'Marisol Jordan', 'John Schrock', 'Anisha Mehta Seltenright', 'James Belmont', 'Michael Eggert', 'Micah Mansfield', 'Dylan French', 'Tracy Myers', 'Jeff Little', 'Kathy Cundiff', 'Karissa Inman', 'Ryan Wizner', 'Leone Breazeale', 'Jim Parkes', 'Cynthia Conner', 'Jen Vance', 'Amanda Bonapace', 'Chance Mitchell', 'James Belmont',
    'Bob Schieler', 'Brian Schieler', 'Royce Schieler', 'David Bourque', 'Scott Dennett', 'Tom Patton', 'Hanney Dao', 'James Arthur', 'Phil Andersch', 'Brandon Main', 'Don Ahern', 'Dan Hobbs', 'Darin Zaruba', 'Derek Henderson', 'Chloe Gatta', 'Chris Anderson', 'Andy Miller', 'Andrew Miller', 'Katie Hawthorne', 'Wayne Morrison', 'Clint Gooch', 'Haley Gooch', 'Marcin Borowski', 'Dawid Kisala', 'Stewart Cooper', 'Lauren Ham', 'Milton Trevino', 'Heath Hardcastle', 'Wayne Harkness', 'Edie Dillman', 'Bob Cleckner', 'Fred Teitman', 'Ryan Martorella', 'Shaun Seifert', 'Osvaldo Marchante', 'Will Gibbs', 'Peter Biddle', 'Ranse Gale', 'Brian Bahr', 'Jamie Mackay', 'Tony Martel', 'Jason Martel', 'Robert Wagoner', 'Jennifer Farley', 'Rachel Rogers', 'Darius Kuzmickas', 'Kuzmickas', 'L. Bagley', 'Bagley', 'Diskin',  # 12/08/2026 web-research contacts
"Daniel Landsem", "Derek Huegel", "Nip Fillingham", "Tuck Fillingham", "Kelly Ward", "Michael Cheatham", "Chris McNeil", "Gerry Hatcher", "Steve Lawler", "Joe Heberling", "Tim Torpey", "Lawrence Scott", "Bill Bigelow", "Matt Kissinger", "Shawn Van Dyken", "Mike Keane", "Jeff Zimmerman", "Ron Bourque", "Kevin Harmoning", "Mike Cousineau", "James Honken", "Liz Holzer", "Elizabeth Holzer", "Terry VanWatermulen", "Clarke Drummond", "Illia Ayers", "Marquis Cofer", "Glenn Cornelius", "Natalie Grandinetti", "Craig Jackson", "Nathan Pinke", "Zach Jones", "Phil Bone", "Nicole Matonis", "Derek Dumont", "Keith Bartley", "Luke Dominique", "Steve Sagedahl", "Paul Okeson", "Jason Hausauer", "Scott Pairolero", "Matthew Winters", "Craig Folkedahl", "Ryan Johnson", "Tayelor Rufsvold", "Spencer Buchholz", "Brian Ferris", "Kim Moriarity", "Paetra Orueta", "Dmitry Yesilevsky", "Anthony Pope", "Tony Pope", "Guy Useldinger", "Jake Colwick", "Gary Hollingsworth", "Monica Jacques", "Darrel Gilliland", "Peter James", "Ronnie Miller", "Blake Jackson", "Don Barber", "Al Harris", "Rodney Langley", "Jamie Holmes", "James Holmes", "Jason P. Hannah", "Erin Flynn", "Chris Hamm", "Preston Clark", "Andrew Troyer", "Kirk Schaekel",
                       "Jen Jellison", "Luke Holwald", "Ryan Stockton", "Ron Procunier", "Sumner Douglas", "Mitch Sklar",
                       "Vaughan Buckley", "Paul Marban", "Kevin Light", "Libby",
                       "David Coltrin", "Jill Cottwitz", "Preston Jennings", "Gene Eidelman", "Paul Comino", "Jason Hannah", "Christian Evans", "Mauricio Garza", "Juan Astorga", "Mahmoud Amrouch", "Adam Cobane", "Sarah Holmes", "Kenny Holmes", "Cecil Phillips", "Alan Solon", "Abraham Taub", "Jim Papa", "Mordechai Klein", "Dylan French", "Thomas M. Saltsgiver", "Curtis Saltsgiver", "Rich Bird", "Kenneth George", "Bob Cramer", "Joel Banks", "Brad Ainslie", "Andrew Troyer", "Damon"
    "Adrian Muhammad",
    "Allan Fisher",
    "Ammon Miller",
    "Angela Towns",
    "Ankur Dobriyal",
    "Antony Kountouris",
    "Ben Bruns",
    "Brant Flowers",
    "Brian Gaudio",
    "Cade Bowolick",
    "Carlos Briceno",
    "Carol Pinke",
    "Chad Cossette",
    "Cheryl Heller",
    "Chris Macies",
    "Chris Osaka",
    "Chrisza Littleton",
    "Cyril Narishkin",
    "Dave Fetzer",
    "David Acord",
    "Doug Henriquez",
    "Durrell Hahn",
    "Ed Trout",
    "Eldon Pinke",
    "Eric Gabster",
    "Erik Ahlgren",
    "Garrett Kener",
    "George Flowers",
    "Gina Crubel",
    "Hannah Brew",
    "Hannah Van Wetter",
    "Israel Ferreyra",
    "James Dunn",
    "James Farrell",
    "James T. Dunn",
    "James Tusino",
    "Jason DeCunzo",
    "Jay Ciokajlo",
    "Jeff Irvine",
    "Jeff Jones",
    "Jeff Meissner",
    "Jeramy Bristol",
    "Jesse Anderson",
    "Jesse Rasmusson",
    "Jim Cossette",
    "Jim Dunn",
    "Joe Perrelli",
    "Jon Meier",
    "Jose Mendietta",
    "Julius Warren",
    "Katie Pinke",
    "Kelly Kruse",
    "Kelly Viken",
    "Kevin Terrell",
    "Louis C. Tusino",
    "Louis Tusino",
    "Manny Dienner",
    "Mark Frey",
    "Matt McConnell",
    "Matt Swaggerty",
    "Matthew Warzala",
    "Melanie Taylor",
    "Michelle Urgo",
    "Nate Arnold",
    "Nicholas Allen",
    "Paul Frey",
    "Paul Tebben",
    "Paulos DeMorais",
    "Rick Urgo",
    "Ricky Martins",
    "Ron Larsen",
    "Sam Atkins",
    "Sarah Glorioso",
    "Scott Upshaw Sr.",
    "Sean Geehan",
    "Shannon Nienast",
    "Sharon Donovan",
    "Tim Larson",
    "Tim Schrock",
    "Tom Stoneburner",
    "Vincent Murray",
    "Vlad Dubovskiy",
    "William Brophy",
    "William Carpenter",
    "William Rykard",
    "Wim De Jager",

    "Ben Shaw",
    "Ben Shaw Sr.",
    "Brad DeHays",
    "Chance Mitchell",
    "Cole Storm",
    "Fedja Jovanovic",
    "James Gregory",
    "Mark Rosen",
    "Mark Turnbull",
    "Matt Schuenke",
    "Nicole Wales",
    "Paul Klimek",
    "Stephen Matic",
    "Timothy Schrock",
    "Tom Duberowski",

    "Chad Cline",
    "Celeste",
    "J. Hunsinger",
    "Rocky Defalco",
    "Allen McKemie",
    "G. Davis",
    "Kam Valgardson",
    "Mark Pritchett",

    "Adam Webster",
    "Alan Dandar",
    "Albert Lamson",
    "Alex Berlin",
    "Amir Michael Borochov",
    "Andrew Bebbington",
    "Andy Mest",
    "Andy Miller",
    "Bethany Coates",
    "Bob Schieler",
    "Brad Sullivan",
    "Brandon Hart",
    "Brett Malky",
    "Brian Abramson",
    "Brian Kuzdas",
    "Brian Nicholson",
    "Brian Schieler",
    "Broch Muhs",
    "Bryan Johnson",
    "Byron Johnson",
    "Calvin T. Yeager",
    "Casey Darkenwald",
    "Chad Walton",
    "Chip Smith",
    "Chris Anderson",
    "Christa Swistak",
    "Christian Lawrence",
    "Clint Gooch",
    "Craig Landri",
    "Dan Emings",
    "Dana Tompkins",
    "Daniel Mendoza",
    "Danielle Betts",
    "Darin Zaruba",
    "Dave Boniello",
    "David Vettraino",
    "Dommonick Chatman",
    "Doug Terrell",
    "Efren Barriga",
    "Eric Kwong",
    "Freddie Jones",
    "Galiano Tiramani",
    "Gerardo Pizarro",
    "Gordon Stott",
    "Greg Barney",
    "Greg Murphy",
    "Heith Bibby",
    "Howard Scott",
    "Jack Abramov",
    "Jared Levy",
    "Jason McDonald",
    "Jason Webster",
    "Jeff Whalen",
    "Jeffrey Knox",
    "Jeffrey Larson",
    "Jerry Hilton",
    "Jim Gabriel",
    "Joe Summerhill",
    "John L. Stoltzfus",
    "John R. Pollion",
    "John Schiavi",
    "Jon Meyer",
    "Joshua Hart",
    "Kate Strattman",
    "Kathryn Wiley",
    "Keith Henderson",
    "Kelsey Walton",
    "Kevin Brown",
    "Linda Kinjo",
    "Lorenzo Chavez",
    "Luke Frost",
    "Matt Mosher",
    "Matthew Slataper",
    "Melissa Hayes",
    "Mike Huntley",
    "Mike Shick",
    "Mike Slataper",
    "Mitzi Garcia",
    "Nadia Sigaran",
    "Nathan Young",
    "Nicholas Ames",
    "Patrick A. Fricchione, Jr.",
    "Paul Law",
    "Paul Lindsley",
    "Paul Troyer",
    "Pete Victoor",
    "R. T. \"Tommy\" Arnold",
    "Rick Murdock",
    "Rick Weston",
    "Robert \"Bob\" Hartle",
    "Robert Gann",
    "Roger Collison",
    "Roger Krulak",
    "Royce Schieler",
    "Russ Soukup",
    "Ryan Bish",
    "Ryan Hu",
    "Sam Hollister",
    "Scott Perry",
    "Scott Stone",
    "Shain Zenor",
    "Skyler Scrimes",
    "Stephen Stump",
    "Steve \"Stevie\" Ebersol",
    "Steve Glenn",
    "Steve Malcom",
    "Tammy McCraw",
    "Tom Smith",
    "Tony Ye",
    "Travis Hicks",
    "Travis Pyke",
    "Trent Hollister",
    "Tyler Anderson",
    "W. Loyd King",
    "Walter \"Wally\" Comer",
    "William Scott",
    "Zachary John",
]
PRIVATE_COLS = ["Email", "Email notes", "Survey_Contact / Contact", "Outreach_Notes (latest)", "Contact", "Excluded_Record_Notes"]
OUTREACH_COLS = ["Outreach_Status", "Outreach_Date", "Survey_Contact / Contact", "Outreach_Notes (latest)"]

PRODUCT = {"Volumetric": "modular_volumetric", "Panelized-Only": "panelized",
           "Volumetric + Panelized": "mixed", "Likely Panelized - verify": "panelized"}
CODE = {"IRC-Modular": "STATE_MODULAR", "HUD-Code": "HUD_CODE",
        "IRC-Modular; HUD-Code": "BOTH", "Unknown": "UNKNOWN"}
# market_segment codes follow the CHECK constraint in schema/schema.sql
SEGMENT = {"SF-Only": "SF", "MF-Only": "MF", "SF-and-MF": "SF_MF", "Mixed-Modular-and-MH": "SF",
           "Commercial-Only": "COMMERCIAL", "Unknown": "UNKNOWN"}
STATUS = {"YES": "active", "NO": "closed"}


EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9.-]+\.[A-Za-z]{2,})?")


_CACHE = {}


def read_sheet(path, sheet):
    if sheet not in _CACHE:
        df = pd.read_excel(path, sheet_name=sheet, header=0, dtype=str).rename(columns=RENAME)
        df = df.dropna(how="all")
        _CACHE[sheet] = df[[c for c in df.columns if not str(c).startswith("Unnamed")]].fillna("")
    return _CACHE[sheet]


def read_tab(path, sheet, flt, prefix):
    df = read_sheet(path, sheet).copy()
    if sheet == "State_Registries":
        df = df[df["Registry"] == flt].drop(columns=["Registry"]).reset_index(drop=True)
        df.insert(0, "row_id", [f"{prefix}{i + 2}" for i in df.index])
        return df
    if sheet == "Change_Log":
        df.insert(0, "row_id", [f"{prefix}{i + 2}" for i in range(len(df))])
        return df
    idc = df.columns[0]
    df = df[df[idc].str.startswith(flt)].copy()
    # public row id keeps the old form (M101, C191, X119, B12): prefix + ID number
    df.insert(0, "row_id", [f"{prefix}{int(v.split('-')[1])}" for v in df[idc]])
    return df.drop(columns=[idc]).reset_index(drop=True)


def main(path):
    path = Path(path)
    OUT.mkdir(parents=True, exist_ok=True)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    frames = {fname: read_tab(path, sheet, flt, prefix) for fname, (sheet, flt, prefix) in TABS.items()}
    frames["Factories"], frames["Candidates_to_Verify"] = frames["manufacturers.csv"], frames["candidates_to_verify.csv"]
    frames["Builders_Deployers"], frames["Change_Log"] = frames["builders_deployers.csv"], frames["change_log.csv"]
    # people named as contacts stay private: collect their names so notes can be scrubbed
    NAME = re.compile(r"\b([A-Z][a-z]+(?:\s[A-Z]\.)?\s(?:[A-Z][a-z]+(?:-[A-Z][a-z]+)?|[A-Z]{2,}[a-z]*))\b")
    names = set()
    contacts_tab = read_sheet(path, "Contacts")
    names.update(n for n in contacts_tab["Name"].astype(str) if NAME.fullmatch(n))
    for df in frames.values():
        for col in ("Survey_Contact / Contact", "Contact"):
            if col in df.columns:
                for v in df[col].dropna().astype(str):
                    names.update(m.group(1) for m in NAME.finditer(v))
    names |= set(EXTRA_PRIVATE_NAMES)
    BIZ = re.compile(r"(?i)\b(build|system|home|custom|modular|structure|manufactur|construct|group|company|industr|"
                     r"inc|llc|corp|sales|office|plant|factory|develop|design|housing|cabin|steel|precision|"
                     r"sagebrush|northwest|dakota|impresa|professional|homes|services|solutions|enterprise|"
                     r"engineer|operation|executive|president|manager|director|project|marketing|estimat|state|county|city)")
    names = {n for n in names if n.split()[0] not in NOT_NAMES and not BIZ.search(n)}
    name_re = re.compile(r"\b(?:" + "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)) + r")\b") if names else None

    def scrub_names(text):
        return name_re.sub("[contact]", text) if name_re is not None else text
    for fname, (sheet, flt, prefix) in TABS.items():
        df, name = frames[fname], sheet
        public = df.drop(columns=[c for c in PRIVATE_COLS if c in df.columns])
        # notes can quote email addresses; keep those out of the committed CSVs
        public = public.apply(lambda col: col.str.replace(EMAIL, "[email]", regex=True))
        if name_re is not None:
            for col in public.columns:
                if re.search(r"note|reason|old value|new value", col, re.I):
                    public[col] = public[col].str.replace(name_re, "[contact]", regex=True)
        if name == "Change_Log" and "Column" in public.columns:
            # contact and outreach edits stay private: keep the row, hide the values
            mask = public["Column"].isin(PRIVATE_COLS + ["Contact", "Outreach_Status", "Outreach_Date"])
            public.loc[mask, ["Old value", "New value"]] = "[private]"
        # registry address fields sometimes hold a person's name instead of a street; drop those
        for col in ("Address as listed", "Address"):
            if col in public.columns:
                public[col] = public[col].where(public[col].fillna("").str.contains(r"\d"), "")
        public.to_csv(OUT / fname, index=False)
        print(f"{name}: {len(df)} rows -> {OUT / fname}")

    # Private contacts (one row per plant row that has an email or named contact).
    # Builders are not plants, so their contacts stay in outreach_log.csv only.
    rows = []
    for name in ("Factories", "Candidates_to_Verify"):
        for _, r in frames[name].iterrows():
            email = (r.get("Email") or "").strip()
            survey = (r.get("Survey_Contact / Contact") or "").strip()
            if not (email or survey):
                continue
            rows.append({
                "contact_id": len(rows) + 1, "plant_id": r.row_id, "producer_id": "",
                "contact_name": survey, "title": "", "email": email.replace("\n", "; "),
                "phone": r.get("Phone") or "",
                "is_primary": "1" if survey.upper().startswith("SURVEY CONTACT") else "0",
                "contact_source": (r.get("Email notes") or "").replace("\n", " "),
                "verified_date": r.get("Outreach_Date") or "",
            })
    pd.DataFrame(rows).to_csv(PRIVATE / "contacts.csv", index=False)

    log = []
    for name in ("Factories", "Candidates_to_Verify", "Builders_Deployers"):
        df = frames[name]
        keep = ["row_id", df.columns[1]] + [c for c in OUTREACH_COLS if c in df.columns]
        log.append(df[keep].rename(columns={df.columns[1]: "company"}))
    pd.concat(log).to_csv(PRIVATE / "outreach_log.csv", index=False)

    # Master plant table for the rest of the pipeline (Factories + Candidates).
    # state_abbr must be a U.S. state in data/reference/states.csv (foreign key); others go in state_raw.
    us = {s["state_abbr"] for s in load_states()}
    plants = []
    for name in ("Factories", "Candidates_to_Verify"):
        for _, r in frames[name].iterrows():
            plants.append({
                "plant_id": r.row_id,
                "plant_name": r.get("Company Name") or "",
                "aka": r.get("Factory Name / Formerly Known As") or "",
                "street": r.get("Street Address") or "",
                "city": r.get("City") or "",
                "state_abbr": (r.get("State") or "") if (r.get("State") or "") in us else "",
                "state_raw": r.get("State") or "",
                "zip": r.get("Zip") or "",
                "website": r.get("Website") or "",
                "us_based": r.get("US_Based") or "",
                "code_basis": CODE.get(r.get("Regulatory_Basis") or "", ""),
                "market_segment": SEGMENT.get(r.get("Residential_Type") or "", ""),
                "product_type": PRODUCT.get(r.get("Build_Method") or "", ""),
                "status": STATUS.get(r.get("Active") or "", "unknown"),
                "residential": "0" if (r.get("Residential_Type") or "") == "Commercial-Only" else "1",
                "row_status": r.get("Row_Status") or "",
                "survey_eligible": r.get("Survey_Eligible") or "",
                "in_survey_frame": "1" if (r.get("Survey_Eligible") or "") == "Eligible" else "0",
                "outreach_status": r.get("Outreach_Status") or "",
                "found_via": r.get("Source") or "",
                "notes": scrub_names(EMAIL.sub("[email]", r.get("Verification_Notes") or "")),
                "source_tab": name,
                "export_date": f"{dt.date.today():%Y-%m-%d}",
            })
    pd.DataFrame(plants).to_csv(PROCESSED / "plants_modular.csv", index=False)
    print(f"plants_modular.csv: {len(plants)} rows; contacts.csv: {len(rows)} rows (private)")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
