app_name = "eudr_compliance"
app_title = "EUDR Compliance"
app_publisher = "ERP Champions"
app_description = "EU Deforestation Regulation (EUDR) traceability, plot review, and export compliance for Frappe / ERPNext v15."
app_email = "info@erpchampions.com"
app_license = "mit"
required_apps = ["frappe", "erpnext"]

# Note: DocType validation runs directly inside each DocType controller's
# validate() method under eudr_compliance/eudr/doctype/*/, so the entire
# eudr/ module can be embedded into uganda_compliance with zero hook edits.
