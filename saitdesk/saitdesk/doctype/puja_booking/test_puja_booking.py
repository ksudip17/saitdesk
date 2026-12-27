import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

from saitdesk.api import create_booking


class TestPujaBooking(IntegrationTestCase):
	"""Each test runs against fresh Pandit and Puja Type records, rolled back afterwards."""

	def setUp(self):
		self.pandit = frappe.get_doc(
			{"doctype": "Pandit", "full_name": "Test Pandit", "is_active": 1}
		).insert()
		self.puja_type = frappe.get_doc(
			{
				"doctype": "Puja Type",
				"puja_name": f"Test Puja {frappe.generate_hash(length=6)}",
				"duration_minutes": 120,
				"base_dakshina": 5000,
				"default_samagri": [{"item_name": "Rice", "qty": 2, "uom": "kg"}],
			}
		).insert()
		self.date = add_days(nowdate(), 30)

	def make_booking(self, start_time, pandit=None, **extra):
		return frappe.get_doc(
			{
				"doctype": "Puja Booking",
				"jajman_name": "Test Family",
				"jajman_phone": "9800000000",
				"address": "Test Address",
				"puja_type": self.puja_type.name,
				"pandit": pandit or self.pandit.name,
				"puja_date": self.date,
				"start_time": start_time,
				"dakshina": 5000,
				**extra,
			}
		)

	# 1. Overlapping booking for the same pandit is rejected
	def test_overlapping_booking_is_rejected(self):
		self.make_booking("10:00:00").insert()  # occupies 10:00 to 12:00

		with self.assertRaises(frappe.ValidationError):
			self.make_booking("11:00:00").insert()

		# back to back is allowed, and a different pandit is allowed
		self.make_booking("12:00:00").insert()
		other = frappe.get_doc({"doctype": "Pandit", "full_name": "Other", "is_active": 1}).insert()
		self.make_booking("11:00:00", pandit=other.name).insert()

	# 2. Commission is calculated correctly
	def test_commission_and_net_amount(self):
		booking = self.make_booking("10:00:00").insert()
		self.assertEqual(booking.end_time, "12:00:00")
		self.assertEqual(booking.commission_amount, 500)  # default 10% of 5000
		self.assertEqual(booking.net_to_pandit, 4500)
		self.assertEqual(len(booking.samagri), 1)  # copied from the Puja Type

		custom = self.make_booking("14:00:00", commission_percent=15).insert()
		self.assertEqual(custom.commission_amount, 750)
		self.assertEqual(custom.net_to_pandit, 4250)

	# 3. A cancelled booking frees the slot
	def test_cancelled_booking_frees_the_slot(self):
		first = self.make_booking("10:00:00").insert()
		first.submit()
		self.assertEqual(first.status, "Confirmed")

		with self.assertRaises(frappe.ValidationError):
			self.make_booking("10:00:00").insert()

		first.cancel()
		self.assertEqual(first.status, "Cancelled")

		self.make_booking("10:00:00").insert()  # now accepted

	# 4. Zero dakshina is kept, not replaced by the base dakshina
	def test_zero_dakshina_stays_zero(self):
		booking = self.make_booking("10:00:00", dakshina=0).insert()
		self.assertEqual(booking.dakshina, 0)
		self.assertEqual(booking.commission_amount, 0)
		self.assertEqual(booking.net_to_pandit, 0)

	# 5. Commission above 100 percent is rejected
	def test_commission_above_100_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_booking("10:00:00", commission_percent=101).insert()

	# 6. Bookings in the past are blocked
	def test_past_booking_is_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			self.make_booking("10:00:00", puja_date=add_days(nowdate(), -1)).insert()

	# 7. An empty dakshina from the API means the base dakshina
	def test_empty_dakshina_from_api_uses_base(self):
		name = create_booking(
			puja_type=self.puja_type.name,
			pandit=self.pandit.name,
			puja_date=self.date,
			start_time="10:00:00",
			jajman_name="Test Family",
			jajman_phone="9800000000",
			address="Test Address",
			dakshina="",
		)
		self.assertEqual(frappe.db.get_value("Puja Booking", name, "dakshina"), 5000)

	# 8. A booking without an address is rejected
	def test_booking_without_address_is_rejected(self):
		with self.assertRaises(frappe.MandatoryError):
			self.make_booking("10:00:00", address=None).insert()
