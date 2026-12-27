import frappe
from frappe import _
from frappe.model.document import Document
from frappe.permissions import add_user_permission

from saitdesk.permissions import FULL_ACCESS_ROLES


class Pandit(Document):
	def validate(self):
		# Linking restricts a user to one Pandit, which must not happen to a manager.
		if self.user and self.has_value_changed("user"):
			if FULL_ACCESS_ROLES & set(frappe.get_roles(self.user)):
				frappe.throw(_("A manager account cannot be linked to a Pandit."))

	def on_update(self):
		"""A Pandit with a linked User gets the Pandit role and can only see their own record."""
		self.remove_old_user_access()
		if not self.user:
			return
		get_user_for_role_change(self.user).add_roles("Pandit")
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
			get_user_for_role_change(old_user).remove_roles("Pandit")


def get_user_for_role_change(name):
	"""A SaitDesk Manager cannot edit users, so saving the Pandit role skips that check.

	Only call this to add or remove the Pandit role.
	"""
	user = frappe.get_doc("User", name)
	user.flags.ignore_permissions = True
	return user
