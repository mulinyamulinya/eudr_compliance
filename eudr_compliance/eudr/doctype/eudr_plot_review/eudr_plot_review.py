from frappe.model.document import Document

from ...validation import validate_plot_review


class EUDRPlotReview(Document):
	def validate(self):
		validate_plot_review(self)
