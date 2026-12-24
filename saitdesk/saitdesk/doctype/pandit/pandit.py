import frappe
from frappe.model.document import Document
from frappe.permissions import add_user_permission


class Pandit(Document):
	def on_update(self):
		"""A Pandit with a linked User gets the Pandit role and can only see their own record."""
		self.remove_old_user_access()
		if not self.user:
			return
		frappe.get_doc("User", self.user).add_roles("Pandit")
		# User Permission: this user may only access Pandit == this record.
		# It also filters every DocType with a Link to Pandit (e.g. Puja Booking).
		add_user_permission("Pandit", self.name, self.user, ignore_permissions=True)

	def remove_old_user_access(self):
		"""When the linked User changes, the previous one must lose access."""
		before = self.get_doc_before_save()
		old_user = before.user if before else None
		if not old_user or old_user == self.user:
			return

		permissions = frappe.get_all(
			"User Permission",
			filters={"user": old_user, "allow": "Pandit", "for_value": self.name},
			pluck="name",
		)
		for name in permissions:
			frappe.delete_doc("User Permission", name, ignore_permissions=True)

		# Without a User Permission the Pandit role would show every booking,
		# so drop the role unless another Pandit record still uses this User.
		if not frappe.db.exists("Pandit", {"user": old_user}):
			frappe.get_doc("User", old_user).remove_roles("Pandit")
