"""Shared validation and mass-balance reconciliation logic for the EUDR module.

Converted from the Agridemo V15 Server Scripts with site-specific hardcoded
values ('Agridemo', 'Kaina Farm', 'EUDR Coffee Allocation') removed or guarded
so the module works on any ERPNext v15 site and embeds cleanly into
`uganda_compliance` without hook edits.
"""

from __future__ import annotations

import json

import frappe


def kgint(v) -> int:
	"""Convert kilograms to positive integer grams (max 3 decimals, <= 1,000,000 kg)."""
	g = float(v or 0) * 1000
	if g <= 0 or g > 1_000_000_000 or abs(g - round(g)) > 0.00001:
		frappe.throw("Enter positive kilograms with at most three decimals, up to one million kg.")
	return int(round(g))


def crop_forms(crop: str | None) -> list[str]:
	if crop == "Coffee":
		return ["Cherry", "Parchment", "Dried cherry", "Green coffee", "Roasted coffee"]
	if crop == "Cocoa":
		return ["Wet beans", "Fermented beans", "Dry beans", "Cocoa nibs", "Cocoa liquor"]
	frappe.throw("Select coffee or cocoa.")


def check_graph(lots: list[dict], plots: dict, today: str) -> list[dict]:
	"""Validate the supply-lot DAG, mass conservation (integer grams), and crop/form rules."""
	codes: dict[str, dict] = {}
	tickets: set[str] = set()
	taken: dict[str, int] = {}
	incoming: dict[str, list[str]] = {}

	for lot in lots:
		code = lot["lot_code"]
		ticket = (lot.get("ticket") or "").strip().lower()
		if not code or code in codes or not ticket or ticket in tickets:
			frappe.throw("Each lot needs a unique code and ticket.")
		codes[code] = lot
		tickets.add(ticket)
		taken[code] = 0
		form = lot.get("product_form")
		if form not in crop_forms(lot.get("crop")) or not lot.get("event_on") or str(lot["event_on"]) > today:
			frappe.throw("Check the crop, output form and date.")
		lot["g"] = kgint(lot.get("output_kg"))

	for lot in lots:
		code = lot["lot_code"]
		kind = lot["operation"]
		training = code.upper().startswith("TEST-EUDR-")
		for field in ["source_plot", "purchase_receipt", "receipt_item", "supplier", "sales_invoice", "sale_item"]:
			value = lot.get(field)
			if value and value.upper().startswith("TEST-EUDR-") != training:
				frappe.throw("Keep training items, growers and documents separate from live lots.")
		if kind not in ["Purchase", "Aggregation", "Processing", "Dispatch"]:
			frappe.throw("Unknown lot operation.")
		if kind != "Purchase" and (
			lot.get("source_plot")
			or lot.get("purchase_receipt")
			or lot.get("supplier")
			or lot.get("receipt_item")
			or lot.get("picked_on")
			or lot.get("rate_ugx")
			or lot.get("cooperative")
		):
			frappe.throw("Remove purchase details on downstream lots.")
		if kind != "Dispatch" and (
			lot.get("sales_invoice")
			or lot.get("sale_item")
			or lot.get("consignee")
			or lot.get("destination_country")
		):
			frappe.throw("Sales links belong on a dispatch only.")
		if kind == "Purchase":
			p = plots.get(lot.get("source_plot"))
			if (
				not p
				or p["crop"] not in [lot["crop"], "Coffee and cocoa"]
				or not lot.get("picked_on")
				or str(lot["picked_on"]) > str(lot["event_on"])
				or not (lot.get("cooperative") or "").strip()
			):
				frappe.throw("Select a matching plot, collection centre and valid harvest date.")
			if lot.get("ingredients") or float(lot.get("rate_ugx") or 0) < 0:
				frappe.throw("Check the purchase price and remove input lots.")
			if lot.get("purchase_receipt") and (not lot.get("receipt_item") or not lot.get("supplier")):
				frappe.throw("Choose the received item and ERP supplier.")
		if kind == "Dispatch" and (
			not (lot.get("consignee") or "").strip()
			or not lot.get("destination_country")
			or (lot.get("sales_invoice") and not lot.get("sale_item"))
		):
			frappe.throw("Enter the consignee, destination and any matching sale item.")
		if kind == "Processing" and not (lot.get("process_note") or "").strip():
			frappe.throw("Record the process, moisture or by-product recovery.")

		links = lot.get("ingredients") or []
		if (kind != "Purchase" and not links) or (kind == "Aggregation" and len(links) < 2):
			frappe.throw("Choose the inputs. Aggregation requires at least two different lots.")

		used: list[str] = []
		weight = 0
		input_form = ""
		for entry in links:
			key = entry.get("source_lot")
			if key and key.upper().startswith("TEST-EUDR-") != training:
				frappe.throw("Training and live lots cannot be combined.")
			parent = codes.get(key)
			qty = kgint(entry.get("input_kg"))
			if not parent or key == code or key in used or parent["operation"] == "Dispatch":
				frappe.throw("Missing, repeated, self-referencing or dispatched input.")
			if str(parent["event_on"]) > str(lot["event_on"]) or parent["crop"] != lot["crop"]:
				frappe.throw("Input crop or date mismatch.")
			if input_form and input_form != parent["product_form"]:
				frappe.throw("Process unlike forms separately before mixing.")
			input_form = parent["product_form"]
			used.append(key)
			taken[key] = taken[key] + qty
			if taken[key] > parent["g"]:
				frappe.throw("Insufficient unallocated mass on an input lot.")
			weight += qty

		if kind != "Purchase" and (
			weight < lot["g"] or (kind != "Processing" and (weight != lot["g"] or input_form != lot["product_form"]))
		):
			frappe.throw("Aggregation and dispatch must conserve mass and form. Processing cannot create mass.")

		incoming[code] = used
		lot["total_input_kg"] = weight / 1000
		lot["loss_kg"] = (weight - lot["g"]) / 1000 if weight else 0
		lot["yield_pct"] = round(100 * lot["g"] / weight, 3) if weight else 0
		lot["intake_value"] = round(float(lot.get("rate_ugx") or 0) * lot["g"] / 1000, 2) if kind == "Purchase" else 0

	ordered: list[dict] = []
	done: set[str] = set()
	for _ in range(len(lots) + 1):
		if len(ordered) == len(lots):
			break
		before = len(ordered)
		for lot in lots:
			code = lot["lot_code"]
			if code not in done and all(key in done for key in incoming[code]):
				done.add(code)
				lot["balance_g"] = lot["g"] - taken[code] if lot["operation"] != "Dispatch" else 0
				ordered.append(lot)
		if len(ordered) == before:
			frappe.throw("Circular lot lineage. Check your inputs.")
	return ordered


def get_lots(locked: bool = False) -> list[dict]:
	tail = " for update" if locked else ""
	active = frappe.db.sql(f"select * from `tabEUDR Supply Lot` order by creation{tail}", as_dict=True)
	parts = frappe.db.sql(
		f"""select parent, source_lot, input_kg
		from `tabEUDR Lot Input`
		where parenttype='EUDR Supply Lot' and parentfield='ingredients'
		order by idx{tail}""",
		as_dict=True,
	)
	lookup: dict[str, list[dict]] = {}
	for x in parts:
		lookup.setdefault(x.parent, []).append({"source_lot": x.source_lot, "input_kg": x.input_kg})
	for x in active:
		x["ingredients"] = lookup.get(x.lot_code, [])
	return active


def reconcile(lots: list[dict], target: str = "") -> None:
	"""Reconcile Purchase/Dispatch lots against submitted ERPNext Purchase Receipts & Sales Invoices."""
	has_historic_table = frappe.db.table_exists("EUDR Coffee Allocation")
	historic_subquery = (
		"(select count(*) from `tabEUDR Coffee Allocation` a where a.parent=s.name) historic,"
		if has_historic_table
		else "0 as historic,"
	)

	volume: dict[tuple, int] = {}
	caps: dict[tuple, list] = {}

	for lot in lots:
		sale = lot["operation"] == "Dispatch"
		key = lot.get("sales_invoice") if sale else lot.get("purchase_receipt")
		item = lot.get("sale_item") if sale else lot.get("receipt_item")
		lot["erp_check"] = "Internal run"
		if lot["operation"] in ["Purchase", "Dispatch"]:
			lot["erp_check"] = "Missing invoice" if sale else "Missing receipt"
			if key and item:
				ref = ("S" if sale else "P", key, item)
				if ref not in caps:
					if sale:
						found = frappe.db.sql(
							f"""select s.posting_date day_posted, s.company, i.item_code, i.item_name,
							i.stock_uom, i.stock_qty qty,
							(select count(*) from `tabSales Invoice` r where r.return_against=s.name and r.docstatus=1) reversals,
							{historic_subquery}
							(select count(*) from `tabEUDR Dispatch Review` d where d.invoice=s.name and d.dispatch_check='Confirmed') direct
							from `tabSales Invoice` s
							join `tabSales Invoice Item` i on i.parent=s.name
							where s.name=%s and i.item_code=%s and s.docstatus=1 and s.is_return=0""",
							(key, item),
							as_dict=True,
						)
					else:
						found = frappe.db.sql(
							"""select p.supplier, p.posting_date day_posted, p.company, i.item_code, i.item_name,
							i.stock_uom, i.stock_qty qty,
							(select count(*) from `tabPurchase Receipt` r where r.return_against=p.name and r.docstatus=1) reversals
							from `tabPurchase Receipt` p
							join `tabPurchase Receipt Item` i on i.parent=p.name
							where p.name=%s and i.item_code=%s and p.docstatus=1 and p.is_return=0""",
							(key, item),
							as_dict=True,
						)
					cap = 0
					ok = bool(found)
					for row in found:
						label = f"{row.item_code} {row.item_name or ''}".lower()
						if (
							row.stock_uom != "Kg"
							or row.qty <= 0
							or row.reversals
							or row.get("historic")
							or row.get("direct")
							or "seedling" in label
							or "fertili" in label
						):
							ok = False
						cap += int(round(row.qty * 1000))
					caps[ref] = [cap if ok else 0, found]
					volume[ref] = 0
				volume[ref] += lot["g"]

	for lot in lots:
		sale = lot["operation"] == "Dispatch"
		key = lot.get("sales_invoice") if sale else lot.get("purchase_receipt")
		item = lot.get("sale_item") if sale else lot.get("receipt_item")
		if key and item:
			ref = ("S" if sale else "P", key, item)
			valid = caps[ref][0] >= volume[ref]
			for row in caps[ref][1]:
				label = f"{row.item_code} {row.item_name or ''}".lower()
				coffee = "coffee" in label
				cocoa = "cocoa" in label or "cacao" in label
				if (
					coffee == cocoa
					or coffee != (lot["crop"] == "Coffee")
					or (
						not sale
						and (
							row.supplier != lot.get("supplier")
							or str(row.day_posted) < str(lot["picked_on"])
						)
					)
				):
					valid = False
			if not valid and lot["lot_code"] == target:
				frappe.throw(
					"Check the submitted ERP record, supplier, crop, return history, existing allocations and available kg."
				)
			lot["erp_check"] = "Matched kg" if valid else "ERP mismatch"


def validate_plot_review(doc) -> None:
	"""Validate EUDR Plot Review and bind it to the live Location version."""
	if doc.farmer and doc.farmer.upper().startswith("TEST-EUDR-"):
		frappe.throw("Use a training plot for training growers. This plot belongs to the direct farm register.")
	if doc.farm_block:
		block = frappe.get_doc("Location", doc.farm_block)
		block.check_permission("read")
		if block.is_group:
			frappe.throw("Select a leaf production block Location (not a group Location).")
		if doc.map_version and doc.map_version != str(block.modified):
			if (
				doc.survey_check != "Pending"
				or doc.forest_check != "Pending"
				or doc.residual_risk != "Unassessed"
			):
				frappe.throw(
					"Block changed. Reset boundary and forest checks to Pending and risk to Unassessed "
					"before refreshing this record. Review the new geometry before signing off."
				)
		doc.map_version = str(block.modified)
		doc.map_copy = block.location


def validate_source_plot(doc) -> None:
	"""Validate EUDR Source Plot GeoJSON boundary (Uganda bounds) and review dates."""
	if doc.plot_code.upper().startswith("TEST-EUDR-") != doc.grower.upper().startswith("TEST-EUDR-"):
		frappe.throw("Keep training plots and growers separate.")
	if doc.plot_code != doc.name or doc.plot_code.upper().startswith("DEMO-"):
		frappe.throw("Use a real plot code outside the reserved DEMO- namespace.")

	if frappe.db.exists("EUDR Source Plot", doc.name):
		old = frappe.get_doc("EUDR Source Plot", doc.name)
		if frappe.db.exists("EUDR Supply Lot", {"source_plot": doc.name}) and (
			old.grower != doc.grower or old.farm_ref != doc.farm_ref or old.crop != doc.crop
		):
			frappe.throw("A purchased plot cannot be reassigned. Register a separate plot.")
		if (
			(old.outline_json or "") != (doc.outline_json or "")
			or old.grower != doc.grower
			or old.farm_ref != doc.farm_ref
			or old.crop != doc.crop
		):
			doc.survey_state = "Pending"
			doc.risk_state = "Pending"
			doc.survey_on = None
			doc.decision_on = None
			doc.through_date = None

	if doc.outline_json:
		obj = json.loads(doc.outline_json)
		parts = obj.get("features") or []
		if obj.get("type") != "FeatureCollection" or len(parts) != 1:
			frappe.throw("Expected one GeoJSON feature.")
		shape = parts[0].get("geometry") or {}
		rings = shape.get("coordinates") or []
		if shape.get("type") != "Polygon" or len(rings) != 1:
			frappe.throw("Expected a single exterior ring.")
		ring = rings[0]
		if len(ring) < 4 or len(ring) > 600 or ring[0] != ring[-1]:
			frappe.throw("Close the polygon. Use 4 to 600 positions.")
		for pt in ring:
			if len(pt) != 2 or not (29 <= pt[0] <= 36 and -2 <= pt[1] <= 5):
				frappe.throw("Check Uganda longitude and latitude.")

	if doc.risk_state == "Negligible risk" and (
		not doc.outline_json
		or doc.survey_state != "Surveyed"
		or not doc.findings
		or not doc.decision_on
		or not doc.through_date
		or not doc.survey_on
		or str(doc.decision_on) > frappe.utils.today()
		or str(doc.decision_on) < str(doc.through_date)
		or str(doc.decision_on) < str(doc.survey_on)
	):
		frappe.throw("Complete survey, investigation and dated findings first.")


def validate_supply_lot(doc) -> None:
	"""Validate EUDR Supply Lot graph integrity, consumed-lot locks, and ERP reconciliation."""
	# Serialise only the traceability ledger. No ERP stock or accounting writes.
	frappe.db.sql("select name from `tabDocType` where name='EUDR Supply Lot' for update")
	if doc.lot_code != doc.name or doc.lot_code.upper().startswith("DEMO-"):
		frappe.throw("Use a unique real lot code outside the reserved DEMO- namespace.")

	plots = {x.name: x for x in frappe.db.sql("select name, crop from `tabEUDR Source Plot`", as_dict=True)}
	old = get_lots(locked=True)
	candidate = doc.as_dict()
	checkset = []
	for lot in old:
		if lot.lot_code != doc.lot_code:
			checkset.append(lot)
		else:
			consumed = any(
				e["source_lot"] == doc.lot_code
				for child in old
				for e in child.ingredients
			)
			if consumed:
				locked_fields = [
					"operation",
					"event_on",
					"source_plot",
					"picked_on",
					"crop",
					"product_form",
					"output_kg",
					"ticket",
					"cooperative",
					"supplier",
					"rate_ugx",
				]
				for k in locked_fields:
					if str(lot.get(k) or "") != str(candidate.get(k) or "") and not (
						k in ["output_kg", "rate_ugx"]
						and float(lot.get(k) or 0) == float(candidate.get(k) or 0)
					):
						frappe.throw("This lot already has descendants. Its source, identity and mass are locked.")
				prior = [(e["source_lot"], kgint(e["input_kg"])) for e in lot.ingredients]
				fresh = [(e["source_lot"], kgint(e["input_kg"])) for e in candidate.ingredients]
				if prior != fresh:
					frappe.throw("Inputs of consumed lots are locked.")

	checkset.append(candidate)
	ordered = check_graph(checkset, plots, frappe.utils.today())
	reconcile(ordered, doc.lot_code)
	doc.total_input_kg = candidate["total_input_kg"]
	doc.loss_kg = candidate["loss_kg"]
	doc.yield_pct = candidate["yield_pct"]
	doc.intake_value = candidate["intake_value"]
