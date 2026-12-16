# The Geography of Industrialized Housing

Mapping where modular and manufactured housing is produced and used across the U.S., with direct implications for Colorado policy.

University of Denver · Center for Housing Research and Innovative Solutions (CHRIS) · Graduate research project, 2026–27 · Principal investigator: Solomon Greene

**Residential Modular Factory Database created and maintained by:** Brandon Miller, Graduate Research Associate, CHRIS · Brandon.miller65@du.edu

**Public map and database:** https://brandon-miller-oss.github.io/industrialized-housing-geography/

## Current focus: the Residential Modular Factory Database

The first deliverable is a national list of U.S. factories that build housing in volumetric modules to state building code. It is the sampling frame for the project's manufacturer survey (fielded January 2027) and the basis of the public map.

| As of 12/16/2026 | |
|---|---|
| Survey-eligible factories | 207 in 38 states |
| Eligible factories confirmed directly by the company | 89 (growing as replies come in) |
| Records in all (factories, builders, closed, out of scope, leads) | 409 |
| Plants placed at their street address on the map | 158 of 207 (the rest at ZIP or city center) |

**Who is eligible:** U.S. plants that ship complete volumetric modules for housing built to state modular code (IRC/IBC), single-family (duplexes count as single-family) and multifamily, including plants that also build HUD-code homes. **Excluded:** HUD-code-only plants, RV and park models, tiny homes on wheels, kits and shells, panelized-only and commercial-only plants, builders and dealers that do not run a factory, and plants outside the U.S. Scope decisions were made with the PI (11/10/2026 and 12/13/2026); see [`docs/factory_database.md`](docs/factory_database.md).

**Sources:** state approved-manufacturer lists (CO, MT, MI, GA, UT, NJ, PA, ME, WI and others), the IIBC list, industry directories (MHBA, MBI), company websites, and direct confirmation from the companies by email and phone.

## How the database is maintained

The working copy is an Excel workbook kept privately by CHRIS (it holds staff contacts and outreach notes). This repo holds a public, contact-free export of it and the website built from that export.

The workbook has one permanent ID per record (`F-` factories, `C-`/`X-` leads, `B-` builders, `P-` contacts, `O-` outreach events, `E-` email copies), a Change_Log of every edit, and a Data_Dictionary tab. Rows are never deleted: offices, dealers and duplicates keep their row and are marked in `Record_Status`.

### Updating the public site

```bash
# 1. Export the workbook to CSVs (contacts go to the git-ignored data/private/ only)
python scripts/export_factory_db.py data/private/ResidentialModular_Factory_Database_<date>.xlsx

# 2. Build the pages and check that no personal data is published
python scripts/build_site.py && python scripts/privacy_check.py

# 3. Copy the pages and downloads into docs/ (published by GitHub Pages), then commit and push
cp output/site/*.html docs/ && cp output/site/data/*.csv docs/data/
```

`privacy_check.py` must pass before anything is pushed.

### Site pages

- `docs/index.html` – map of survey-eligible factories with filters, state shading and a state summary
- `docs/database.html` – searchable list; opens on eligible factories, with an "All records" switch
- `docs/about.html` – scope, sources, field glossary, privacy, citation and embed code
- `docs/chris-map.html` (copy of the map) and `docs/map.html` (redirect) keep older links working

Map dots use the plant coordinates in the workbook (U.S. Census geocoder, street level where the address matches; otherwise ZIP or city center).

Embed the map: `<iframe src="https://brandon-miller-oss.github.io/industrialized-housing-geography/?embed=1" width="100%" height="820" style="border:0"></iframe>`

### Privacy

No contact names, emails, phone numbers, outreach notes or verification details are published. Contacts stay in the private workbook and `data/private/` (git-ignored). Survey responses are confidential and reported only in aggregate.

## Status

**Factory database and survey frame**

- [x] Built the national list from state registries, directories and company websites
- [x] Verified scope and eligibility for every record; no records left "being verified" except new leads
- [x] Public map, searchable database and About page in the CHRIS style
- [x] Plant coordinates (street-level for most plants)
- [ ] Survey contacts: named contact with a working email for every eligible factory (118 of 207 as of 12/16; outreach and calls ongoing)
- [ ] Large multi-plant manufacturers (Cavco, Champion, Clayton, Sunbelt) – contacts through headquarters (PI)
- [ ] Freeze the survey frame before the January launch
- [ ] After the survey: switch the public site to a version without survey fields (`scripts/public_mode.py`)

**Later phases (tooling built, not yet run on real data)**

The repo also contains a broader research database for later phases: plant and shipment data, demographics and need, policy, cost and schedule, and hazards. It builds `output/ihg.sqlite` and `output/ihg.gpkg` (ArcGIS Pro / QGIS).

| Layer | Question it answers | Main sources |
|---|---|---|
| Producers / plants | Who builds factory-built homes, and where? | Factory database, MHI plant list (HUD-code) |
| Distribution | Where are the homes shipped? | Census/IBTS shipments by state, manufacturer survey |
| Usage / stock | Where are factory-built homes already on the ground? | ACS (mobile homes by tract), mobile home parks |
| Policy | What rules help or hinder them? | Colorado legislation (HB22-1282, SB25-002), multistate scan |
| Need | Where is affordability pressure highest? | ACS income, values and rent burden; HUD AMI; CHAS |
| Cost / schedule | How much cheaper or faster is factory-built? | Survey, developer pro formas, project records |
| Hazards | Where do wildfire risk and housing need overlap? | FEMA National Risk Index, USFS Wildfire Risk to Communities |

Planned uses include the CHRIS data library, an industrialized-housing chapter of the *State of Housing in Colorado* report, a factory-built scenario in the Terner Housing Policy Simulator, and CHFA Prop 123 Modular / IHIP tracking. See [`docs/source_inventory.md`](docs/source_inventory.md) for every dataset, its geography and its gaps, and [`docs/data_dictionary.md`](docs/data_dictionary.md) for the research schema.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q
python scripts/build_db.py --states-shp data/raw/cb_2023_us_state_20m.zip
```

## Repo layout

```
data/
  reference/   source inventory, states, public "why not eligible" reasons   (committed)
  seed/        hand-compiled records: policies, IHIP awards                  (committed)
  processed/   public export of the factory database (factory_db/*.csv) and plants_modular.csv
  raw/         downloads                                                     (git-ignored)
  private/     the workbook, contacts and outreach log                       (git-ignored)
docs/          published website + documentation (GitHub Pages)
schema/        schema.sql for the research database
scripts/       export, site build, privacy check, and one loader per source
survey/        early draft questions, kept for reference (the project survey is led by the survey consultant)
tests/         offline tests with synthetic fixtures
output/        built site and database                                       (git-ignored)
```

## How to cite

Miller, B. (2026). *Residential Modular Factory Database*. Geography of Industrialized Housing project, Center for Housing Research and Innovative Solutions, University of Denver. https://brandon-miller-oss.github.io/industrialized-housing-geography/
