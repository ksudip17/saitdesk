# SaitDesk Architecture

This document describes the design.

## 1. Where the code lives

```
frappe-bench/
  apps/
    frappe/        the framework
    saitdesk/      this repo
      saitdesk/
        hooks.py           app config: scheduler, fixtures, doc events
        api.py             whitelisted methods for the frontend
        saitdesk/          the module: one folder per DocType
  sites/
    saitdesk.localhost/    one site: its own database and config
  config/, env/, logs/, Procfile
```

An app is code. A site is a tenant with its own database. The app is installed on the site.

## 2. DocTypes and relations

```
Pandit (master)                 Puja Type (master)
  full_name                       puja_name
  phone                           duration_minutes
  languages                       base_dakshina
  is_active                       description
  user -> User                    default_samagri  --> [Samagri Item] (child table)
        |                                  |
        |                                  | copied on create if empty
        v                                  v
                 Puja Booking (submittable, SAIT-.YYYY.-.####)
                   jajman_name, jajman_phone, address
                   puja_type -> Puja Type
                   pandit    -> Pandit
                   puja_date, start_time, end_time (computed)
                   samagri   --> [Samagri Item] (child table)
                   dakshina, commission_percent,
                   commission_amount, net_to_pandit
                   status
```

- Link field: a foreign key to another DocType.
- Child table: rows that belong to a parent document and cannot exist alone. Samagri Item is the child table in both Puja Type and Puja Booking.

## 3. Booking lifecycle

```
Draft (docstatus 0)  --submit-->  Confirmed (docstatus 1)  --cancel--> Cancelled (docstatus 2)
```

- `validate` runs on save and submit: computes end time and amounts, blocks past dates, rejects overlapping bookings for the same Pandit.
- `on_submit` sets status Confirmed.
- `on_cancel` sets status Cancelled. Cancelled bookings are ignored by the overlap check, so the slot is free again.
- Concurrency: the Pandit row is locked with `SELECT ... FOR UPDATE` before the overlap check, so two simultaneous requests cannot both pass it.

## 4. How a client talks to Frappe

```
React / HTTP  --HTTP-->  /api/method/saitdesk.api.get_available_pandits
                         /api/method/saitdesk.api.create_booking
                         /api/resource/<DocType>   (auto REST)
```

- Whitelisted methods expose only the operations a frontend needs.
- Auth: session cookie from `/api/method/login`, or token `api_key:api_secret`.
- The React page in `frontend/` uses the session cookie through the Vite dev proxy, so local development needs no CORS setup.

The Pandit Earnings report (Script Report) totals submitted bookings per Pandit and follows the caller's permissions.

A daily job at 18:00 (`tasks.py`) emails each Pandit about tomorrow's confirmed bookings. `reminder_sent_on` prevents duplicates. It needs an outgoing Email Account.

## 5. Runtime processes

`bench start` runs: web server (8000), Socket.IO (9000), a background worker, the scheduler, two Redis instances (cache 13000, queue 11000), and an asset watcher.
