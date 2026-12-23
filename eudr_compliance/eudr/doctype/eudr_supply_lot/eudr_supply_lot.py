from frappe.model.document import Document

from ...validation import validate_supply_lot


class EUDRSupplyLot(Document):
	def validate(self):
		validate_supply_lot(self)
