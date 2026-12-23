"""Read-only whitelisted API endpoints for the EUDR module.

Replaces the original Agridemo Server Script APIs:
- `chain_review` (was `agr_demo_eudr_chain_v3`)
- `export_checks` (was `agr_demo_export_v4`)
"""

from __future__ import annotations

import json

import frappe

from .validation import check_graph, get_lots, kgint, reconcile

EXAMPLE_DATA = {
	"growers": [
		{"name": "DEMO-G1", "producer_name": "Example grower 1", "district": "Example district", "identity_check": "Pending", "country": "Uganda"},
		{"name": "DEMO-G2", "producer_name": "Example grower 2", "district": "Example district", "identity_check": "Pending", "country": "Uganda"},
		{"name": "DEMO-G3", "producer_name": "Example grower 3", "district": "Example district", "identity_check": "Pending", "country": "Uganda"},
		{"name": "DEMO-G4", "producer_name": "Example grower 4", "district": "Example district", "identity_check": "Pending", "country": "Uganda"},
	],
	"plots": [
		{"name": "DEMO-P1", "grower": "DEMO-G1", "farm_ref": "Example farm 1", "crop": "Coffee", "outline_json": json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"estimated": True}, "geometry": {"type": "Polygon", "coordinates": [[[31.321, 1.21], [31.322, 1.21], [31.3222, 1.211], [31.3212, 1.2112], [31.321, 1.21]]]}}]}), "risk_state": "Pending", "survey_state": "Field estimate"},
		{"name": "DEMO-P2", "grower": "DEMO-G2", "farm_ref": "Example farm 2", "crop": "Coffee", "outline_json": json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"estimated": True}, "geometry": {"type": "Polygon", "coordinates": [[[31.341, 1.22], [31.342, 1.22], [31.3422, 1.221], [31.3412, 1.2212], [31.341, 1.22]]]}}]}), "risk_state": "Pending", "survey_state": "Field estimate"},
		{"name": "DEMO-P3", "grower": "DEMO-G3", "farm_ref": "Example farm 3", "crop": "Cocoa", "outline_json": json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"estimated": True}, "geometry": {"type": "Polygon", "coordinates": [[[31.361, 1.23], [31.362, 1.23], [31.3622, 1.231], [31.3612, 1.2312], [31.361, 1.23]]]}}]}), "risk_state": "Pending", "survey_state": "Field estimate"},
		{"name": "DEMO-P4", "grower": "DEMO-G4", "farm_ref": "Example farm 4", "crop": "Cocoa", "outline_json": json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"estimated": True}, "geometry": {"type": "Polygon", "coordinates": [[[31.381, 1.24], [31.382, 1.24], [31.3822, 1.241], [31.3812, 1.2412], [31.381, 1.24]]]}}]}), "risk_state": "Pending", "survey_state": "Field estimate"},
	],
	"lots": [
		{"lot_code": "DEMO-IN1", "name": "DEMO-IN1", "ticket": "DEMO-IN1-T", "operation": "Purchase", "crop": "Coffee", "product_form": "Cherry", "output_kg": 300, "event_on": "2026-06-03", "ingredients": [], "record_check": "Pending", "source_plot": "DEMO-P1", "picked_on": "2026-06-02", "cooperative": "Example cooperative", "rate_ugx": 3500},
		{"lot_code": "DEMO-IN2", "name": "DEMO-IN2", "ticket": "DEMO-IN2-T", "operation": "Purchase", "crop": "Coffee", "product_form": "Cherry", "output_kg": 200, "event_on": "2026-06-03", "ingredients": [], "record_check": "Pending", "source_plot": "DEMO-P2", "picked_on": "2026-06-02", "cooperative": "Example cooperative", "rate_ugx": 3600},
		{"lot_code": "DEMO-IN3", "name": "DEMO-IN3", "ticket": "DEMO-IN3-T", "operation": "Purchase", "crop": "Cocoa", "product_form": "Wet beans", "output_kg": 120, "event_on": "2026-06-03", "ingredients": [], "record_check": "Pending", "source_plot": "DEMO-P3", "picked_on": "2026-06-02", "cooperative": "Example cooperative", "rate_ugx": 5500},
		{"lot_code": "DEMO-IN4", "name": "DEMO-IN4", "ticket": "DEMO-IN4-T", "operation": "Purchase", "crop": "Cocoa", "product_form": "Wet beans", "output_kg": 80, "event_on": "2026-06-03", "ingredients": [], "record_check": "Pending", "source_plot": "DEMO-P4", "picked_on": "2026-06-02", "cooperative": "Example cooperative", "rate_ugx": 5600},
		{"lot_code": "DEMO-C-MIX", "name": "DEMO-C-MIX", "ticket": "DEMO-C-MIX-T", "operation": "Aggregation", "crop": "Coffee", "product_form": "Cherry", "output_kg": 500, "event_on": "2026-06-04", "ingredients": [{"source_lot": "DEMO-IN1", "input_kg": 300}, {"source_lot": "DEMO-IN2", "input_kg": 200}], "record_check": "Pending"},
		{"lot_code": "DEMO-C-MILL", "name": "DEMO-C-MILL", "ticket": "DEMO-C-MILL-T", "operation": "Processing", "crop": "Coffee", "product_form": "Green coffee", "output_kg": 100, "event_on": "2026-06-15", "ingredients": [{"source_lot": "DEMO-C-MIX", "input_kg": 500}], "record_check": "Pending", "process_note": "Illustrative drying and milling"},
		{"lot_code": "DEMO-C-OUT", "name": "DEMO-C-OUT", "ticket": "DEMO-C-OUT-T", "operation": "Dispatch", "crop": "Coffee", "product_form": "Green coffee", "output_kg": 60, "event_on": "2026-06-16", "ingredients": [{"source_lot": "DEMO-C-MILL", "input_kg": 60}], "record_check": "Pending", "consignee": "Example buyer", "destination_country": "Belgium"},
		{"lot_code": "DEMO-B-MIX", "name": "DEMO-B-MIX", "ticket": "DEMO-B-MIX-T", "operation": "Aggregation", "crop": "Cocoa", "product_form": "Wet beans", "output_kg": 200, "event_on": "2026-06-04", "ingredients": [{"source_lot": "DEMO-IN3", "input_kg": 120}, {"source_lot": "DEMO-IN4", "input_kg": 80}], "record_check": "Pending"},
		{"lot_code": "DEMO-B-DRY", "name": "DEMO-B-DRY", "ticket": "DEMO-B-DRY-T", "operation": "Processing", "crop": "Cocoa", "product_form": "Dry beans", "output_kg": 80, "event_on": "2026-06-15", "ingredients": [{"source_lot": "DEMO-B-MIX", "input_kg": 200}], "record_check": "Pending", "process_note": "Illustrative fermentation and drying"},
		{"lot_code": "DEMO-B-OUT", "name": "DEMO-B-OUT", "ticket": "DEMO-B-OUT-T", "operation": "Dispatch", "crop": "Cocoa", "product_form": "Dry beans", "output_kg": 50, "event_on": "2026-06-16", "ingredients": [{"source_lot": "DEMO-B-DRY", "input_kg": 50}], "record_check": "Pending", "consignee": "Example buyer", "destination_country": "Belgium"},
	],
}


def _require_system_manager() -> None:
	user = frappe.session.user
	if user == "Guest" or (
		user != "Administrator"
		and not frappe.db.exists("Has Role", {"parenttype": "User", "parent": user, "role": "System Manager"})
	):
		frappe.throw("System Manager access required.")


def _attach_private_evidence_ids(growers: list[dict], plots: list[dict], lots: list[dict]) -> None:
	proof: dict[tuple, str] = {}
	files = frappe.db.sql(
		"""select name, file_url, attached_to_doctype, attached_to_name
		from tabFile
		where is_folder=0 and is_private=1
		and attached_to_doctype in ('EUDR Farmer', 'EUDR Source Plot', 'EUDR Supply Lot')""",
		as_dict=True,
	)
	for f in files:
		if (f.file_url or "").startswith("/private/files/"):
			proof[(f.attached_to_doctype, f.attached_to_name, f.file_url)] = f.name

	for doctype, rows, fields in [
		("EUDR Farmer", growers, ["identity_file"]),
		("EUDR Source Plot", plots, ["survey_proof", "rights_proof", "forest_proof"]),
		("EUDR Supply Lot", lots, ["lot_proof"]),
	]:
		for row in rows:
			for field in fields:
				row[field] = proof.get((doctype, row.name, row.get(field)))


@frappe.whitelist()
def chain_review(action: str = "live") -> dict:
	"""Read-only EUDR supply-chain traceability review (replaces `agr_demo_eudr_chain_v3`)."""
	_require_system_manager()
	mode = action or "live"
	if mode not in ["live", "example", "training"]:
		frappe.throw("Read-only trace review.")

	today = frappe.utils.today()
	if mode == "example":
		example = json.loads(json.dumps(EXAMPLE_DATA))
		growers = example["growers"]
		plots = example["plots"]
		lots = example["lots"]
		existing = []
		today = "2026-12-17"
	else:
		growers = frappe.db.sql(
			"""select name, producer_name, identity_check, identity_file, registry_reference, country, district
			from `tabEUDR Farmer` order by name""",
			as_dict=True,
		)
		plots = frappe.db.sql("select * from `tabEUDR Source Plot` order by name", as_dict=True)
		lots = get_lots(locked=False)
		if mode == "training":
			growers = [a for a in growers if a["name"].upper().startswith("TEST-EUDR-")]
			plots = [a for a in plots if a["name"].upper().startswith("TEST-EUDR-")]
			lots = [a for a in lots if a["lot_code"].upper().startswith("TEST-EUDR-")]
		else:
			growers = [a for a in growers if not a["name"].upper().startswith("TEST-EUDR-")]
			plots = [a for a in plots if not a["name"].upper().startswith("TEST-EUDR-")]
			lots = [a for a in lots if not a["lot_code"].upper().startswith("TEST-EUDR-")]
		existing = frappe.db.sql("select name, location from tabLocation where is_group=0", as_dict=True)
		_attach_private_evidence_ids(growers, plots, lots)

	mapping = {p["name"]: p for p in plots}
	ordered = check_graph(lots, mapping, today)
	if mode in ["live", "training"]:
		reconcile(ordered, "")
	else:
		for x in ordered:
			x["erp_check"] = "Example only"

	return {
		"mode": mode,
		"today": today,
		"growers": growers,
		"plots": plots,
		"lots": ordered,
		"existing": existing,
		"filing": False,
		"version": "3.0",
	}


@frappe.whitelist()
def export_checks(action: str = "live", scenario: str = "saved") -> dict:
	"""Read-only EUDR export readiness check (replaces `agr_demo_export_v4`)."""
	_require_system_manager()
	mode = action or "live"
	if mode not in ["live", "training"]:
		frappe.throw("Open the training or live register.")
	case4 = scenario or "saved"
	if case4 not in ["mixed", "tenure", "complete", "saved"] or (mode != "training" and case4 != "saved"):
		frappe.throw("Scenarios require the training register.")

	today = frappe.utils.today()
	growers = frappe.db.sql(
		"""select name, producer_name, identity_check, identity_file, supplier, registry_reference, country, district
		from `tabEUDR Farmer` order by name""",
		as_dict=True,
	)
	plots = frappe.db.sql("select * from `tabEUDR Source Plot` order by name", as_dict=True)
	lots = get_lots(locked=False)
	if mode == "training":
		growers = [a for a in growers if a["name"].upper().startswith("TEST-EUDR-")]
		plots = [a for a in plots if a["name"].upper().startswith("TEST-EUDR-")]
		lots = [a for a in lots if a["lot_code"].upper().startswith("TEST-EUDR-")]
	else:
		growers = [a for a in growers if not a["name"].upper().startswith("TEST-EUDR-")]
		plots = [a for a in plots if not a["name"].upper().startswith("TEST-EUDR-")]
		lots = [a for a in lots if not a["lot_code"].upper().startswith("TEST-EUDR-")]

	existing = frappe.db.sql("select name, location from tabLocation where is_group=0", as_dict=True)
	_attach_private_evidence_ids(growers, plots, lots)

	mapping = {p["name"]: p for p in plots}
	ordered = check_graph(lots, mapping, today)
	reconcile(ordered, "")

	simulate = mode == "training" and case4 != "saved"
	people = {f["name"]: f for f in growers}
	allowed = ["C1", "C2", "B1", "B2"]
	known: dict[str, dict] = {}

	for p in plots:
		who = people.get(p["grower"])
		ok = bool(who and who.get("country") == "Uganda" and who.get("identity_check") == "Checked" and who.get("registry_reference") and who.get("identity_file"))
		survey = bool(p.get("outline_json") and p.get("survey_proof") and p.get("survey_state") == "Surveyed" and p.get("survey_on") and str(p["survey_on"]) <= today)
		land = bool(p.get("rights_proof"))
		forest = bool(p.get("forest_proof") and p.get("through_date") and p.get("findings") and str(p["through_date"]) <= today)
		risk = bool(
			p.get("risk_state") == "Negligible risk"
			and p.get("decision_on")
			and str(p["decision_on"]) <= today
			and str(p["decision_on"]) >= str(p.get("through_date"))
			and str(p["decision_on"]) >= str(p.get("survey_on"))
		)
		alert = bool(p.get("risk_state") in ["Investigate", "Hold"] or p.get("survey_state") == "Disputed" or (who and who.get("identity_check") == "Hold"))
		why = "Investigate the recorded hold or dispute."
		is_demo = False
		for suffix in allowed:
			if (
				simulate
				and p["name"] == f"TEST-EUDR-PLOT-{suffix}"
				and p["grower"] == f"TEST-EUDR-G-{suffix}"
				and who
				and who.get("supplier") == f"TEST-EUDR-SUP-{suffix}"
				and p.get("farm_ref") == f"TEST-EUDR-FARM-{suffix}"
				and who.get("country") == "Uganda"
				and p.get("outline_json")
			):
				is_demo = True
				ok = True
				survey = True
				land = not (suffix == "C2" and case4 == "mixed")
				alert = suffix == "B2" and case4 in ["mixed", "tenure"]
				forest = not alert
				risk = land and forest
				why = "Simulated conversion in 2023. Isolate this origin and investigate the land-use history."

		gaps = []
		if alert:
			gaps.append(why)
		if not ok:
			gaps.append("Verify identity and private registration evidence.")
		if not survey:
			gaps.append("Verify the boundary and dated survey.")
		if not land:
			gaps.append("Obtain land rights evidence.")
		if not forest and not alert:
			gaps.append("Review dated forest and land-use evidence.")
		if not risk and not gaps:
			gaps.append("Complete the dated risk assessment.")
		if mode == "training" and not is_demo:
			gaps.append("Training evidence cannot support release.")

		p["review4"] = {
			"identity": ok,
			"boundary": survey,
			"rights": land,
			"history": forest,
			"assessment": risk,
			"simulated": is_demo,
			"reasons": gaps,
			"level": 2 if alert else (1 if gaps else 0),
		}
		known[p["name"]] = p

	proof: dict[tuple, int] = {}
	inv: dict[tuple, int] = {}
	stock: dict[str, int] = {}
	if mode == "training":
		for row in frappe.db.sql(
			"""select s.voucher_no as voucher, e.batch_no as batch, e.qty as qty, s.actual_qty as actual
			from `tabStock Ledger Entry` s
			join `tabSerial and Batch Entry` e on s.serial_and_batch_bundle=e.parent
			where s.is_cancelled=0 and e.is_cancelled=0 and s.voucher_no like 'TEST-EUDR-%'""",
			as_dict=True,
		):
			k = (row.voucher, row.batch)
			if row.actual == row.qty:
				proof[k] = proof.get(k, 0) + int(round(row.qty * 1000))
			stock[row.batch] = stock.get(row.batch, 0) + int(round(row.qty * 1000))
		for row in frappe.db.sql(
			"""select i.parent as voucher, i.purchase_receipt as ref_no, i.item_code as item, i.stock_qty as qty
			from `tabPurchase Invoice Item` i
			join `tabPurchase Invoice` v on v.name=i.parent
			join `tabPurchase Receipt` r on r.name=i.purchase_receipt and v.supplier=r.supplier
			where v.docstatus=1 and v.is_return=0 and i.parent like 'TEST-EUDR-%'
			union all
			select i.parent, i.delivery_note, i.item_code, i.stock_qty
			from `tabSales Invoice Item` i
			join `tabSales Invoice` v on v.name=i.parent
			join `tabDelivery Note` r on r.name=i.delivery_note and r.customer=v.customer
			where v.docstatus=1 and v.is_return=0 and i.parent like 'TEST-EUDR-%'""",
			as_dict=True,
		):
			k = (row.voucher, row.ref_no, row.item)
			inv[k] = inv.get(k, 0) + int(round(row.qty * 1000))

	prior: dict[str, dict] = {}
	for lot in ordered:
		lot_id = lot["lot_code"]
		kind = lot["operation"]
		links = lot["ingredients"]
		sites: list[str] = []
		problems: list[str] = []
		rank = 0
		if kind == "Purchase":
			sites.append(lot["source_plot"])
			f = people.get(known[lot["source_plot"]]["grower"])
			if not f or not lot.get("supplier") or f.get("supplier") != lot.get("supplier"):
				problems.append(f"{lot_id} / grower and supplier mismatch")
				rank = 2
		for ln in links:
			before = prior[ln["source_lot"]]
			rank = max(rank, before["level"])
			for plot in before["plots"]:
				if plot not in sites:
					sites.append(plot)
			for why in before["reasons"]:
				if why not in problems:
					problems.append(why)
		for plot in sites:
			p = known[plot]
			chk = p["review4"]
			rank = max(rank, chk["level"])
			for why in chk["reasons"]:
				msg = f"{plot} / {why}"
				if msg not in problems:
					problems.append(msg)
			if not chk["simulated"] and (not p.get("through_date") or str(p["through_date"]) < str(lot["event_on"])):
				text = f"{plot} / extend evidence through the lot date"
				if text not in problems:
					problems.append(text)
		ledger = True
		if kind in ["Purchase", "Dispatch"] and lot.get("erp_check") != "Matched kg":
			ledger = False
		if mode == "training":
			ref = lot["purchase_receipt"] if kind == "Purchase" else lot["ticket"]
			if kind != "Dispatch" and (proof.get((ref, lot_id)) != lot["g"] or stock.get(lot_id) != lot["balance_g"]):
				ledger = False
			for ln in links:
				if proof.get((ref, ln["source_lot"])) != -kgint(ln["input_kg"]):
					ledger = False
			if kind == "Purchase" and inv.get((lot["ticket"], ref, lot["receipt_item"])) != lot["g"]:
				ledger = False
			if kind == "Dispatch" and inv.get((lot["sales_invoice"], ref, lot["sale_item"])) != lot["g"]:
				ledger = False
		if not ledger:
			rank = 2
			problems.append(f"{lot_id} / ERP quantity, invoice or batch mismatch")
		if not simulate and (lot.get("record_check") != "Checked" or not lot.get("lot_proof")):
			problems.append(f"{lot_id} / verify private lot evidence")
		if lot.get("record_check") == "Disputed":
			rank = 2
			problems.append(f"{lot_id} / disputed lot")
		if not sites:
			rank = 2
			problems.append("No contributing plot.")
		if problems:
			rank = max(1, rank)
		decision = {
			"level": rank,
			"reasons": problems,
			"plots": sites,
			"ledger": ledger,
			"test_pass": bool(simulate and rank == 0 and kind == "Dispatch"),
			"release": False,
		}
		prior[lot_id] = decision
		lot["guard4"] = decision

	return {
		"mode": mode,
		"today": today,
		"growers": growers,
		"plots": plots,
		"lots": ordered,
		"existing": existing,
		"filing": False,
		"version": "3.0",
		"review": "4.0",
		"scenario": case4,
		"can_ship": False,
	}
