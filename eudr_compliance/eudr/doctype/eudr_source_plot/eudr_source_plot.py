from frappe.model.document import Document

from ...validation import validate_source_plot


class EUDRSourcePlot(Document):
	def validate(self):
		validate_source_plot(self)
