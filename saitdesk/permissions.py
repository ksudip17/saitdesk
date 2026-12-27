"""A Pandit sees only their own records, even if their User Permission is missing."""

import frappe

FULL_ACCESS_ROLES = {"System Manager", "SaitDesk Manager"}


def is_limited_to_own_records(user):
	roles = set(frappe.get_roles(user))
	return "Pandit" in roles and not roles & FULL_ACCESS_ROLES


def pandit_query(user, doctype=None):
	if not is_limited_to_own_records(user):
		return ""
	return f"`tabPandit`.`user` = {frappe.db.escape(user)}"


def booking_query(user, doctype=None):
	if not is_limited_to_own_records(user):
		return ""
	return (
		"`tabPuja Booking`.`pandit` in "
		f"(select `name` from `tabPandit` where `user` = {frappe.db.escape(user)})"
	)


# Frappe treats a falsy result as "denied", so these must return True to allow.
def has_pandit_permission(doc, user=None, **kwargs):
	user = user or frappe.session.user
	return not is_limited_to_own_records(user) or doc.user == user


def has_booking_permission(doc, user=None, **kwargs):
	user = user or frappe.session.user
	return not is_limited_to_own_records(user) or frappe.db.get_value("Pandit", doc.pandit, "user") == user
