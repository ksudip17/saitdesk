import frappe
from frappe import _
from frappe.utils import flt, get_first_day, today


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	return [
		{"fieldname": "pandit", "label": _("Pandit"), "fieldtype": "Link", "options": "Pandit", "width": 160},
		{"fieldname": "bookings", "label": _("Bookings"), "fieldtype": "Int", "width": 100},
		{"fieldname": "dakshina", "label": _("Dakshina"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "commission_amount", "label": _("Commission"), "fieldtype": "Currency", "width": 140},
		{"fieldname": "net_to_pandit", "label": _("Net To Pandit"), "fieldtype": "Currency", "width": 140},
	]


def get_data(filters):
	from_date = filters.from_date or get_first_day(today())
	to_date = filters.to_date or today()
	conditions = {"docstatus": 1, "puja_date": ["between", [from_date, to_date]]}
	if filters.pandit:
		conditions["pandit"] = filters.pandit

	# get_list applies the caller's permissions, so a Pandit only gets their own bookings
	bookings = frappe.get_list(
		"Puja Booking",
		filters=conditions,
		fields=["pandit", "dakshina", "commission_amount", "net_to_pandit"],
		limit_page_length=0,
	)

	rows = {}
	for booking in bookings:
		row = rows.setdefault(
			booking.pandit,
			{"pandit": booking.pandit, "bookings": 0, "dakshina": 0, "commission_amount": 0, "net_to_pandit": 0},
		)
		row["bookings"] += 1
		for field in ("dakshina", "commission_amount", "net_to_pandit"):
			row[field] += flt(booking[field])

	return [rows[pandit] for pandit in sorted(rows)]
