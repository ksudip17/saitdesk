from datetime import datetime, timedelta

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_time, getdate, now_datetime


class PujaBooking(Document):
	def validate(self):
		self.set_times()
		self.block_past_booking()
		self.copy_default_samagri()
		self.calculate_amounts()
		self.check_pandit_overlap()

	# ---- helpers -------------------------------------------------------

	def get_start_datetime(self):
		return datetime.combine(getdate(self.puja_date), get_time(self.start_time))

	def set_times(self):
		duration = frappe.db.get_value("Puja Type", self.puja_type, "duration_minutes") or 0
		if duration <= 0:
			frappe.throw(_("Puja duration must be more than 0 minutes."))
		start = self.get_start_datetime()
		end = start + timedelta(minutes=duration)
		if end.date() != start.date():
			frappe.throw(_("A puja must finish on the same day it starts."))
		self.end_time = end.strftime("%H:%M:%S")

	def block_past_booking(self):
		if self.get_start_datetime() < now_datetime():
			frappe.throw(_("Cannot book a puja in the past."))

	def copy_default_samagri(self):
		if self.samagri:
			return
		puja_type = frappe.get_cached_doc("Puja Type", self.puja_type)
		for row in puja_type.default_samagri:
			self.append("samagri", {"item_name": row.item_name, "qty": row.qty, "uom": row.uom})

	def calculate_amounts(self):
		if self.dakshina is None:
			self.dakshina = frappe.db.get_value("Puja Type", self.puja_type, "base_dakshina") or 0
		if flt(self.dakshina) < 0:
			frappe.throw(_("Dakshina cannot be negative."))
		if not 0 <= flt(self.commission_percent) <= 100:
			frappe.throw(_("Commission % must be between 0 and 100."))
		self.commission_amount = flt(
			flt(self.dakshina) * flt(self.commission_percent) / 100,
			self.precision("commission_amount"),
		)
		self.net_to_pandit = flt(
			flt(self.dakshina) - self.commission_amount, self.precision("net_to_pandit")
		)

	def check_pandit_overlap(self):
		try:
			# 1. Lock this Pandit's row until the request's transaction ends.
			#    A second request for the same Pandit waits here.
			is_active = frappe.db.get_value("Pandit", self.pandit, "is_active", for_update=True)
			if not is_active:
				frappe.throw(_("Pandit {0} is not active.").format(self.pandit))

			# 2. Overlap check. "for update" makes this a locking read, so it sees
			#    the latest committed rows even under REPEATABLE READ.
			clash = frappe.db.sql(
				"""
				select name from `tabPuja Booking` force index (pandit_puja_date_index)
				where pandit = %(pandit)s
					and puja_date = %(date)s
					and docstatus < 2
					and name != %(name)s
					and start_time < %(end)s
					and end_time > %(start)s
				limit 1
				for update
				""",
				{
					"pandit": self.pandit,
					"date": self.puja_date,
					"name": self.name or "",
					"start": self.start_time,
					"end": self.end_time,
				},
			)
		except frappe.QueryDeadlockError:
			# Two requests locked each other. The database rolled one back safely.
			frappe.throw(_("Another booking for this Pandit is being processed. Please try again."))

		if clash:
			frappe.throw(
				_("Pandit {0} is already booked in that time slot ({1}).").format(self.pandit, clash[0][0])
			)

	# ---- lifecycle -----------------------------------------------------

	def on_submit(self):
		self.db_set("status", "Confirmed")

	def on_cancel(self):
		self.db_set("status", "Cancelled")


def on_doctype_update():
	# The overlap check forces this index, so its locking read scans only one
	# Pandit's bookings for the day.
	frappe.db.add_index("Puja Booking", ["pandit", "puja_date"])
