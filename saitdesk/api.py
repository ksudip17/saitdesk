from datetime import datetime, timedelta

import frappe
from frappe import _
from frappe.utils import get_time, getdate


def _require(**fields):
	"""Throw a clear error if any named argument is empty."""
	missing = [name for name, value in fields.items() if not value]
	if missing:
		frappe.throw(_("Missing required field(s): {0}").format(", ".join(missing)))


@frappe.whitelist()
def get_available_pandits(puja_type=None, puja_date=None, start_time=None):
	"""Active pandits with no booking that overlaps the requested slot."""
	_require(puja_type=puja_type, puja_date=puja_date, start_time=start_time)

	duration = frappe.db.get_value("Puja Type", puja_type, "duration_minutes")
	if not duration:
		frappe.throw(_("Puja Type {0} not found").format(puja_type), frappe.DoesNotExistError)

	start = datetime.combine(getdate(puja_date), get_time(start_time))
	end = start + timedelta(minutes=duration)
	if end.date() != start.date():
		frappe.throw(_("A puja must finish on the same day it starts."))

	busy = frappe.db.sql_list(
		"""
		select distinct pandit from `tabPuja Booking`
		where puja_date = %(date)s
			and docstatus < 2
			and start_time < %(end)s
			and end_time > %(start)s
		""",
		{"date": start.date(), "start": start.strftime("%H:%M:%S"), "end": end.strftime("%H:%M:%S")},
	)

	filters = {"is_active": 1}
	if busy:
		filters["name"] = ["not in", busy]

	# get_list respects the caller's permissions (get_all would bypass them)
	return frappe.get_list(
		"Pandit",
		filters=filters,
		fields=["name", "full_name", "phone", "languages"],
		order_by="full_name asc",
	)


@frappe.whitelist(methods=["POST"])
def create_booking(
	puja_type=None,
	pandit=None,
	puja_date=None,
	start_time=None,
	jajman_name=None,
	jajman_phone=None,
	address=None,
	dakshina=None,
):
	"""Create and submit a Puja Booking. Returns the booking name."""
	_require(
		puja_type=puja_type,
		pandit=pandit,
		puja_date=puja_date,
		start_time=start_time,
		jajman_name=jajman_name,
		jajman_phone=jajman_phone,
		address=address,
	)

	booking = frappe.get_doc(
		{
			"doctype": "Puja Booking",
			"puja_type": puja_type,
			"pandit": pandit,
			"puja_date": puja_date,
			"start_time": start_time,
			"jajman_name": jajman_name,
			"jajman_phone": jajman_phone,
			"address": address,
			"dakshina": None if dakshina == "" else dakshina,  # empty means: use the Puja Type base dakshina
		}
	)
	booking.insert()  # runs validate: overlap check, locking, amounts
	booking.submit()  # sets status Confirmed
	return booking.name
