from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today

from saitdesk.tasks import send_booking_reminders


class TestBookingReminders(IntegrationTestCase):
	def setUp(self):
		self.email = f"{frappe.generate_hash(length=8)}@example.com"
		frappe.get_doc(
			{"doctype": "User", "email": self.email, "first_name": "Test", "send_welcome_email": 0}
		).insert()
		self.pandit = frappe.get_doc(
			{"doctype": "Pandit", "full_name": "Reminder Pandit", "is_active": 1, "user": self.email}
		).insert()
		self.puja_type = frappe.get_doc(
			{
				"doctype": "Puja Type",
				"puja_name": f"Reminder Puja {frappe.generate_hash(length=6)}",
				"duration_minutes": 60,
				"base_dakshina": 1000,
			}
		).insert()

	def make_booking(self, days, start_time="09:00:00"):
		return frappe.get_doc(
			{
				"doctype": "Puja Booking",
				"puja_type": self.puja_type.name,
				"pandit": self.pandit.name,
				"puja_date": add_days(today(), days),
				"start_time": start_time,
				"jajman_name": "Test Family",
				"jajman_phone": "9800000000",
				"address": "Test Address",
			}
		).insert()

	def reminders_sent(self):
		"""Run the job and count the emails for this test's Pandit."""
		with patch("frappe.sendmail") as sendmail:
			send_booking_reminders()
		for call in sendmail.call_args_list:
			if call.kwargs["recipients"] == [self.email]:
				self.assertIn("Test Address", call.kwargs["message"])
		return sum(call.kwargs["recipients"] == [self.email] for call in sendmail.call_args_list)

	def test_reminds_once_for_tomorrow(self):
		booking = self.make_booking(1)
		booking.submit()

		self.assertEqual(self.reminders_sent(), 1)
		self.assertTrue(frappe.db.get_value("Puja Booking", booking.name, "reminder_sent_on"))
		self.assertEqual(self.reminders_sent(), 0)

	def test_skips_drafts_cancelled_and_other_dates(self):
		self.make_booking(1)  # draft
		cancelled = self.make_booking(1, "11:00:00")
		cancelled.submit()
		cancelled.cancel()
		self.make_booking(2).submit()

		self.assertEqual(self.reminders_sent(), 0)
