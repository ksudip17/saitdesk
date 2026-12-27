import frappe
from frappe import _
from frappe.utils import add_days, escape_html, format_time, now_datetime, today


def send_booking_reminders():
	"""Email each Pandit about their confirmed bookings for tomorrow, once per booking."""
	bookings = frappe.get_all(
		"Puja Booking",
		filters={
			"docstatus": 1,
			"puja_date": add_days(today(), 1),
			"reminder_sent_on": ["is", "not set"],
		},
		fields=["name", "pandit", "puja_type", "start_time", "jajman_name", "jajman_phone", "address"],
		order_by="start_time asc",
	)

	for booking in bookings:
		user = frappe.db.get_value("Pandit", booking.pandit, "user")
		email = user and frappe.db.get_value("User", {"name": user, "enabled": 1}, "email")
		if not email:
			frappe.logger("saitdesk").warning(f"No reminder for {booking.name}: Pandit has no active user")
			continue

		try:
			frappe.sendmail(
				recipients=[email],
				subject=_("Puja tomorrow at {0}").format(format_time(booking.start_time)),
				message=_("{0} at {1} for {2}, phone {3}. Address: {4}. Booking {5}.").format(
					escape_html(booking.puja_type),
					format_time(booking.start_time),
					escape_html(booking.jajman_name),
					escape_html(booking.jajman_phone),
					escape_html(booking.address or ""),
					booking.name,
				),
			)
		except Exception:
			# keep going: one bad address must not stop the other reminders
			frappe.log_error(title=f"Reminder failed for {booking.name}")
			continue

		frappe.db.set_value(
			"Puja Booking", booking.name, "reminder_sent_on", now_datetime(), update_modified=False
		)
