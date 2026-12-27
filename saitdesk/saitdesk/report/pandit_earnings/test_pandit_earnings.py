import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from saitdesk.api import create_booking
from saitdesk.saitdesk.report.pandit_earnings.pandit_earnings import execute


class TestPanditEarnings(IntegrationTestCase):
	def setUp(self):
		self.puja_type = frappe.get_doc(
			{
				"doctype": "Puja Type",
				"puja_name": f"Report Puja {frappe.generate_hash(length=6)}",
				"duration_minutes": 60,
				"base_dakshina": 1000,
			}
		).insert()
		self.date = add_days(nowdate(), 30)

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_user(self):
		email = f"{frappe.generate_hash(length=8)}@example.com"
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "Test", "send_welcome_email": 0}
		).insert()
		return email

	def make_pandit(self, user=None):
		return frappe.get_doc(
			{"doctype": "Pandit", "full_name": "Report Pandit", "is_active": 1, "user": user}
		).insert()

	def book(self, pandit, start_time):
		return create_booking(
			puja_type=self.puja_type.name,
			pandit=pandit.name,
			puja_date=self.date,
			start_time=start_time,
			jajman_name="Test Family",
			jajman_phone="9800000000",
			address="Test Address",
		)

	def run_report(self, **filters):
		return execute({"from_date": self.date, "to_date": self.date, **filters})[1]

	def test_totals_skip_cancelled_bookings(self):
		pandit = self.make_pandit()
		self.book(pandit, "09:00:00")
		self.book(pandit, "11:00:00")
		cancelled = self.book(pandit, "13:00:00")
		frappe.get_doc("Puja Booking", cancelled).cancel()

		row = self.run_report(pandit=pandit.name)[0]
		self.assertEqual(row["bookings"], 2)
		self.assertEqual(row["dakshina"], 2000)
		self.assertEqual(row["commission_amount"], 200)
		self.assertEqual(row["net_to_pandit"], 1800)

	def test_pandit_sees_only_own_earnings(self):
		user = self.make_user()
		own = self.make_pandit(user)
		other = self.make_pandit()
		self.book(own, "09:00:00")
		self.book(other, "09:00:00")

		frappe.set_user(user)
		self.assertEqual([row["pandit"] for row in self.run_report()], [own.name])

	def test_changing_user_removes_old_access(self):
		old_user, new_user = self.make_user(), self.make_user()
		pandit = self.make_pandit(old_user)

		pandit.user = new_user
		pandit.save()

		self.assertNotIn("Pandit", frappe.get_roles(old_user))
		self.assertFalse(
			frappe.db.exists("User Permission", {"user": old_user, "allow": "Pandit", "for_value": pandit.name})
		)
		self.assertIn("Pandit", frappe.get_roles(new_user))
