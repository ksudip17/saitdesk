import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from saitdesk.api import create_booking


class TestPermissions(IntegrationTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def make_user(self, *roles):
		email = f"{frappe.generate_hash(length=8)}@example.com"
		user = frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "Test", "send_welcome_email": 0}
		).insert()
		if roles:
			user.add_roles(*roles)
		return email

	def make_pandit(self, user=None):
		return frappe.get_doc(
			{"doctype": "Pandit", "full_name": "Permission Pandit", "is_active": 1, "user": user}
		).insert()

	def make_booking(self, pandit):
		puja_type = frappe.get_doc(
			{
				"doctype": "Puja Type",
				"puja_name": f"Permission Puja {frappe.generate_hash(length=6)}",
				"duration_minutes": 60,
				"base_dakshina": 1000,
			}
		).insert()
		return create_booking(
			puja_type=puja_type.name,
			pandit=pandit.name,
			puja_date=add_days(nowdate(), 30),
			start_time="09:00:00",
			jajman_name="Test Family",
			jajman_phone="9800000000",
			address="Test Address",
		)

	def test_manager_can_link_and_unlink_a_user(self):
		manager, user = self.make_user("SaitDesk Manager"), self.make_user()

		frappe.set_user(manager)
		pandit = self.make_pandit(user)
		self.assertIn("Pandit", frappe.get_roles(user))

		pandit.user = None
		pandit.save()
		self.assertNotIn("Pandit", frappe.get_roles(user))

	def test_manager_account_cannot_be_linked(self):
		manager = self.make_user("SaitDesk Manager")

		with self.assertRaises(frappe.ValidationError):
			self.make_pandit(manager)

	def test_pandit_role_without_a_pandit_record_sees_nothing(self):
		booking = self.make_booking(self.make_pandit())
		user = self.make_user("Pandit")

		frappe.set_user(user)
		self.assertEqual(frappe.get_list("Puja Booking"), [])
		self.assertEqual(frappe.get_list("Pandit"), [])
		self.assertFalse(frappe.has_permission("Puja Booking", "read", doc=booking))

	def test_own_records_only_even_without_user_permission(self):
		user = self.make_user()
		own_pandit = self.make_pandit(user)
		own = self.make_booking(own_pandit)
		other = self.make_booking(self.make_pandit())
		frappe.db.delete("User Permission", {"user": user})
		frappe.clear_cache(user=user)

		frappe.set_user(user)
		self.assertEqual(frappe.get_list("Puja Booking", pluck="name"), [own])
		self.assertTrue(frappe.has_permission("Puja Booking", "read", doc=own))
		self.assertFalse(frappe.has_permission("Puja Booking", "read", doc=other))
