import frappe
from frappe.model.document import Document
from frappe.permissions import add_user_permission


class Pandit(Document):
	def on_update(self):
		"""A Pandit with a linked User gets the Pandit role and can only see their own record."""
		if not self.user:
			return
		frappe.get_doc("User", self.user).add_roles("Pandit")
		# User Permission: this user may only access Pandit == this record.
		# It also filters every DocType with a Link to Pandit (e.g. Puja Booking).
		add_user_permission("Pandit", self.name, self.user, ignore_permissions=True)
