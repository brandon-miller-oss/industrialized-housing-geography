# Residential Modular Factory Database

**Created and maintained by:** Brandon Miller, Graduate Research Associate, Center for Housing Research and Innovative Solutions (CHRIS), University of Denver · Brandon.miller65@du.edu

The factory database lists U.S. factories that build residential volumetric modular housing, with the contacts used for the manufacturer survey. The working copy is an Excel workbook kept in the CHRIS shared folder; this repo holds a version-controlled export of it.

## Files

| Path | What it is | In git? |
|---|---|---|
| `data/processed/factory_db/manufacturers.csv` | Factories tab: one row per plant (including not-eligible rows, marked by Survey_Eligible and Record_Status) | Yes |
| `data/processed/factory_db/candidates_to_verify.csv` | Leads tab, `C-` rows: possible factories and their decision (Stage: Open, Promoted, Out of scope, Closed, Duplicate, Builder…) | Yes |
| `data/processed/factory_db/builders_deployers.csv` | Builders and developers that use modular but don't run factories (low priority) | Yes |
| `data/processed/factory_db/excluded.csv` | Leads tab, `X-` rows: records from the old Excluded tab (non-U.S., commercial-only, closed, duplicates) | Yes |
| `data/processed/factory_db/state_registry_co.csv` | Colorado DOLA factory-built registry (FB Manufacturers + Multi-Family Factory), pulled 11/08/2026 | Yes |
| `data/processed/factory_db/state_registry_mt.csv` | Montana DLI approved factory-built manufacturers (9/02/2026), reviewed 11/13/2026 | Yes |
| `data/processed/factory_db/state_registry_mi.csv` | Michigan LARA approved manufacturers (Rev 09/26), reviewed 11/13/2026 | Yes |
| `data/processed/factory_db/state_registry_ga.csv` | Georgia DCA industrialized buildings active directory (4/15/2026), with occupancy approvals | Yes |
| `data/processed/factory_db/state_registry_ut.csv` | Utah DFCM approved modular manufacturers (10/27/2026) | Yes |
| `data/processed/factory_db/state_registry_nj.csv` | New Jersey DCA approved manufacturer list (received 11/16/2026) | Yes |
| `data/processed/factory_db/state_registry_pa.csv` | Pennsylvania DCED approved manufacturer list with approval type (received 11/16/2026) | Yes |
| `data/processed/factory_db/state_registry_me.csv` | Maine Manufactured Housing Board active manufacturer licenses (received 11/16/2026) | Yes |
| `data/processed/factory_db/state_registry_wi.csv` | Wisconsin DSPS manufactured home manufacturer credentials (7/15/2026) | Yes |
| `data/processed/factory_db/state_registry_*.csv` (UT, NJ, PA, ME, WI, IIBC…) | Other state and IIBC lists, from the workbook's State_Registries tab | Yes |
| `data/processed/factory_db/change_log.csv` | Every edit made to the workbook, with old value, new value and reason | Yes |
| `data/processed/plants_modular.csv` | Master plant table (Manufacturers + Candidates) in the `plants` schema used by `build_db.py` and `export_survey_frame.py` | Yes |
| `data/private/ResidentialModular_Factory_Database_<date>.xlsx` | The workbook itself | No (has contacts) |
| `data/private/contacts.csv` | Emails, named contacts and confirmed survey contacts | No (PII) |
| `data/private/outreach_log.csv` | Outreach status, date and latest note for every row | No (PII) |

Email addresses are removed from the committed CSVs; notes that quoted an address show `[email]`.

## Record IDs

The workbook was reorganized on 12/09/2026 (v2 layout). Every record has a permanent ID in column A that never changes, so tabs can be sorted freely and notes refer to IDs, never row numbers:

| Prefix | Tab | Public ID in the CSVs |
|---|---|---|
| `F-` | Factories | `M` + number (e.g. `F-0213` → `M213`) |
| `C-` / `X-` | Leads (C = from the candidate list, X = from the old Excluded tab) | `C` / `X` + number |
| `B-` | Builders_Deployers | `B` + number |
| `P-`, `O-`, `E-` | Contacts, Outreach_Log, Email_Copies | private, not exported |

Rows are never deleted. Records that are not plants – offices, dealers moved to Builders_Deployers, and duplicates – keep their row and are marked in the `Record_Status` column (12/15/2026; before that the label was part of the company name, e.g. "(NOT A FACTORY – …)"). Any value in `Record_Status` makes a row Not eligible, and the website leaves those rows off the factory list.

## Scope and classification

A factory is in scope for the survey when it is in the U.S., builds **volumetric** modules (complete 3D boxes), builds **residential** units and is **not HUD-code only**. Mixed modular/HUD plants are in. Panelized-only plants are out.

| Workbook column | Values | `plants_modular.csv` field |
|---|---|---|
| Build_Method | Volumetric · Volumetric + Panelized · Panelized-Only · Likely Panelized - verify · Unknown | `product_type`: modular_volumetric · mixed · panelized |
| Regulatory_Basis | IRC-Modular · HUD-Code · IRC-Modular; HUD-Code · Unknown | `code_basis`: STATE_MODULAR · HUD_CODE · BOTH · UNKNOWN |
| Residential_Type | SF-Only · MF-Only · SF-and-MF · Mixed-Modular-and-MH · MH-Only · Commercial-Only · Unknown | `market_segment`: SF · MF · SF_MF · COMMERCIAL · UNKNOWN |
| Active | YES · NO · UNKNOWN | `status`: active · closed · unknown |
| Survey_Eligible (formula) | Eligible · Check · Not eligible | `in_survey_frame` = 1 when Eligible |

**Scope decisions (11/10/2026 and 12/13/2026, with Solomon Greene):** RV and park-model units (ANSI 119.5 / NFPA 1192), tiny homes on wheels, and unfinished kits, shells or chassis are **out of scope**. Only complete dwelling units built to the state program (IRC modular / state factory-built code) count. Shops that build both, such as Fading West, stay in for their state-code modular production only. **Duplexes count as single-family.** Container-based builders with a state modular approval are in (tagged container-based). Cabin and shed shops are in only if they hold a state modular approval for dwellings or sell finished code-certified homes. Builders and dealers that do not run a factory are always out.

## Updating the export

1. Save the latest workbook into `data/private/` (it must have been opened and saved in Excel, or recalculated, so formula columns have values).
2. Run:

   ```bash
   python scripts/export_factory_db.py data/private/ResidentialModular_Factory_Database_<date>.xlsx
   python scripts/export_survey_frame.py      # optional: survey mailing list -> output/ (git-ignored)
   ```

3. Review `git diff --stat`, then commit the CSVs with a message describing what changed (for example "Factory DB 11/09: 9 replies, VBC Tracy plant added").

## Public web page (GitHub Pages)

The site is published from `docs/`: `index.html` (map of survey-eligible factories), `database.html` (searchable list of all records) and `about.html` (scope, sources, field glossary, citation). The pages contain only the public fields in the committed CSVs – no emails, phones, contact names, notes, outreach status or verification details. Map dots use the plant coordinates in the workbook (`Latitude`, `Longitude`, `Location_Precision`; U.S. Census geocoder, street level where the address matches, otherwise ZIP or city center).

Rebuild after each export:

```bash
python scripts/export_factory_db.py data/private/ResidentialModular_Factory_Database_<date>.xlsx
python scripts/build_site.py && python scripts/privacy_check.py
cp output/site/*.html docs/ && cp output/site/data/*.csv docs/data/
```

Anyone with the Pages link can open the page, and the `docs/` folder's other files are published too, so keep anything private out of `docs/`.
