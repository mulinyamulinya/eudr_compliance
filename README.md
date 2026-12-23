# EUDR Compliance (Frappe / ERPNext v15)

Standalone Frappe v15 app implementing **EU Deforestation Regulation (EUDR)** grower registration, source plot & GeoJSON polygon review, forest screening, supply-lot mass-balance traceability, and export dispatch review for coffee and cocoa exporters.

Packaged from the EUDR customizations on **Agridemo V15** (`agridemo-restore-161226.jh.frappe.cloud`) with all hardcoded site-specific references removed/parameterized, and organized as a **self-contained `eudr` module** ready to embed directly into `erpchampions/uganda_compliance`.

---

## Included Components (`eudr_compliance/eudr/`)

### Standard DocTypes (module: `EUDR`)
1. **EUDR Farmer** (`eudr_farmer`) — grower/cooperative identity and registration evidence.
2. **EUDR Source Plot** (`eudr_source_plot`) — WGS84 GeoJSON polygon, survey evidence, tenure/land-rights & dated forest review.
3. **EUDR Supply Lot** (`eudr_supply_lot`) — `Purchase`, `Aggregation`, `Processing`, and `Dispatch` chain-of-custody ledger with ERP `Purchase Receipt` / `Sales Invoice` kg reconciliation.
4. **EUDR Lot Input** (`eudr_lot_input`) — child table linking contributing input lots and kg used.
5. **EUDR Plot Review** (`eudr_plot_review`) — production block (`Location`) review bound to `Location.modified` version snapshot.
6. **EUDR Forest Screen** (`eudr_forest_screen`) — 2020 tree cover baseline and 2021–2025 loss screening record.
7. **EUDR Dispatch Review** (`eudr_dispatch_review`) — dispatch verification, shipment details, HS code, importer response, and DDS reference.

### Python Validation & APIs (converted from DB Server Scripts)
- `eudr/validation.py` — shared integer-gram mass-balance graph checks, GeoJSON polygon validation (Uganda bounds `29°–36°E`, `-2°–5°N`), ERP `Purchase Receipt` / `Sales Invoice` reconciliation, and DocType `validate()` handlers.
  - Because `validate()` is called directly from each DocType controller (`EUDRPlotReview`, `EUDRSourcePlot`, `EUDRSupplyLot`), **no `hooks.py` `doc_events` entries are required**.
- `eudr/api.py` — whitelisted read-only API methods (`System Manager` only):
  - `chain_review(action="live"|"training"|"example")` (replaces `agr_demo_eudr_chain_v3`)
  - `export_checks(action="live"|"training", scenario="saved"|"mixed"|"tenure"|"complete")` (replaces `agr_demo_export_v4`)

### Workspaces
- **EUDR** — quick links & shortcuts to all EUDR registers and standard ERPNext links.
- **EUDR Supply Chain** — supply lot traceability, source plots, growers, and ERP documents.
- **EUDR Export Review** — dispatch review, forest screening, plot review, and export invoices/deliveries.

### Portability Improvements over Source Site
- Removed hardcoded `'Agridemo'` / `'Agridemo (Demo)'` company names — reconciliation now uses the document's actual `company` (defaulting to the site's default Company).
- Removed hardcoded `'Kaina Farm'` parent `Location` restriction — works with any non-group `Location`.
- Guarded optional `tabEUDR Coffee Allocation` lookup with `frappe.db.table_exists("EUDR Coffee Allocation")`.
- Replaced Server Scripts with standard Frappe Python controllers and whitelisted module methods (no `server_script_enabled` dependency).

> **Note:** Wave 1/2 components that depended on Agridemo's custom `Harvest Record` DocType (`EUDR Coffee Allocation`, `Sales Invoice-custom_coffee_fifo_allocations`, `AgriDemo EUDR - Sales Invoice`, `agr_demo_eudr_v1`, `agr_demo_eudr_review_v2`, and the 2 `Harvest Record`-based Query Reports) were intentionally excluded so this app has zero non-standard dependencies.

---

## How to Embed into `erpchampions/uganda_compliance`

This app is structured so embedding takes **3 steps**:

1. **Copy the module folder:**
   ```bash
   cp -r eudr_compliance/eudr_compliance/eudr/ uganda_compliance/uganda_compliance/eudr/
   ```
2. **Register the module in `uganda_compliance/uganda_compliance/modules.txt`:**
   Add a new line:
   ```text
   EUDR
   ```
3. **Migrate & deploy:**
   ```bash
   bench --site <site> migrate
   ```
   *(No `hooks.py` edits are required because validation runs directly inside each DocType's Python controller. If you previously installed `eudr_compliance` standalone on a site, uninstall it only after migrating the data or transferring DocType ownership.)*
