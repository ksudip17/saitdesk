"""Two real database connections race for the same Pandit and time slot.

Unlike the other tests, this one commits data, because a second connection cannot
see uncommitted rows. It deletes what it created afterwards.
"""

import threading

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, nowdate

TIMEOUT = 30


class TestBookingConcurrency(IntegrationTestCase):
	def setUp(self):
		self.created = []
		self.addCleanup(self.delete_created)

		self.pandit = self.create({"doctype": "Pandit", "full_name": "Race Pandit", "is_active": 1})
		self.puja_type = self.create(
			{
				"doctype": "Puja Type",
				"puja_name": f"Race Puja {frappe.generate_hash(length=6)}",
				"duration_minutes": 60,
				"base_dakshina": 1000,
			}
		)
		# Two drafts that do not clash yet. Editing them takes no naming series lock,
		# so only the locking in check_pandit_overlap can stop a double booking.
		self.first = self.create_draft("09:00:00")
		self.second = self.create_draft("14:00:00")
		frappe.db.commit()

	def create(self, values):
		doc = frappe.get_doc(values).insert()
		self.created.append((doc.doctype, doc.name))
		return doc.name

	def create_draft(self, start_time):
		return self.create(
			{
				"doctype": "Puja Booking",
				"puja_type": self.puja_type,
				"pandit": self.pandit,
				"puja_date": add_days(nowdate(), 30),
				"start_time": start_time,
				"jajman_name": "Test Family",
				"jajman_phone": "9800000000",
				"address": "Test Address",
			}
		)

	def delete_created(self):
		frappe.db.rollback()
		for doctype, name in reversed(self.created):
			frappe.delete_doc(doctype, name, force=True, ignore_permissions=True)
		frappe.db.commit()

	def test_two_edits_cannot_take_the_same_slot(self):
		site, sites_path = frappe.local.site, frappe.local.sites_path
		first_saved, may_commit = threading.Event(), threading.Event()
		second_started, second_done = threading.Event(), threading.Event()
		errors = {}

		def move_to_eleven(key, name, before_save, after_save):
			# each thread gets its own Frappe context and database connection
			try:
				frappe.init(site, sites_path=sites_path)
				frappe.connect()
				booking = frappe.get_doc("Puja Booking", name)
				booking.start_time = "11:00:00"
				before_save()
				booking.save()
				after_save()
				frappe.db.commit()
			except Exception as error:
				errors[key] = error
			finally:
				frappe.destroy()

		def hold_the_lock():
			first_saved.set()
			may_commit.wait(TIMEOUT)

		def first():
			move_to_eleven("first", self.first, lambda: None, hold_the_lock)

		def second():
			move_to_eleven("second", self.second, second_started.set, lambda: None)
			second_done.set()

		threads = [threading.Thread(target=first), threading.Thread(target=second)]
		try:
			threads[0].start()
			self.assertTrue(first_saved.wait(TIMEOUT), f"first save did not finish: {errors}")
			threads[1].start()
			self.assertTrue(second_started.wait(TIMEOUT), f"second save did not start: {errors}")
			# the first transaction is still open, so the second one has to wait for it
			self.assertFalse(second_done.wait(2), "second save did not wait for the lock")
		finally:
			may_commit.set()
			for thread in threads:
				if thread.ident:
					thread.join(TIMEOUT)

		self.assertNotIn("first", errors)
		# "already booked" or "please try again": both mean the second edit was rejected
		self.assertIsInstance(errors.get("second"), frappe.ValidationError, errors)

		frappe.db.commit()  # start a new transaction so the other connections' work is visible
		at_eleven = frappe.get_all(
			"Puja Booking", filters={"pandit": self.pandit, "start_time": "11:00:00"}, pluck="name"
		)
		self.assertEqual(at_eleven, [self.first])
