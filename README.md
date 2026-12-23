# SaitDesk

Puja booking and Pandit scheduling, built on the Frappe framework (v16).

"Sait" (साइत) is the auspicious time fixed for a ritual in Nepal. A family (Jajman) books a Pandit for a Puja at a date and time. Double-booking a Pandit is prevented for bookings created through the app (`validate` + row lock). Each booking carries the required Samagri (ritual items), a dakshina amount, and a platform commission.

Draft bookings also reserve their slot.

> Status: work in progress. The sections below say what is built and what is planned.

## Features

| Feature | Frappe component | Status |
|---|---|---|
| Pandit, Puja Type, Samagri Item masters | DocType, Child Table | Done |
| Puja Booking with approval lifecycle | Submittable DocType (docstatus 0/1/2) | Done |
| No double booking of a Pandit | Controller `validate` + row lock | Done |
| Commission and net payout calculation | Controller | Done |
| Booking API for a React frontend | Whitelisted methods | Done |
| Roles: SaitDesk Manager, Pandit | Roles, User Permissions, fixtures | Done |
| Daily reminder for tomorrow's bookings | Scheduler event | Planned |
| Pandit Earnings report | Script Report | Planned |
| Automated tests | IntegrationTestCase (v16 name of FrappeTestCase) | Done |
| Minimal React booking page | React (Vite) + Frappe REST | Planned |

## Tech stack

- Frappe Framework v16 (Python 3.14)
- MariaDB 11.8
- Redis (cache, queue, realtime)
- Node 24 and Yarn (asset build)
- React with Vite (frontend, planned)

## Setup

Prerequisites: Python 3.14, Node 24, Yarn, MariaDB 11.8, Redis, `uv`, `bench`.

```bash
# 1. Create a bench on the version-16 branch
bench init frappe-bench --frappe-branch version-16 --python python3.14
cd frappe-bench

# 2. Create a site
bench new-site saitdesk.localhost

# 3. Get this app and install it on the site
bench get-app https://github.com/ksudip17/saitdesk.git --branch main
bench --site saitdesk.localhost install-app saitdesk

# 4. Run everything (web, socketio, workers, scheduler, redis)
bench start
```

Open http://saitdesk.localhost:8000 and log in as `Administrator` with the password you chose during `new-site`.

Local note: if port 3306 is already used by another MySQL, run MariaDB on another port and pass
`--db-host 127.0.0.1 --db-port <port>` to `bench new-site`.

## API usage

Base URL: `http://saitdesk.localhost:8000`

Two auth options:
- Session: `POST /api/method/login` with `{"usr": "...", "pwd": "..."}`, then reuse the cookie.
- Token: header `Authorization: token <api_key>:<api_secret>` (generate keys on the User form, API Access section).

### Whitelisted methods

```bash
# Pandits free for a slot
curl -G "$BASE/api/method/saitdesk.api.get_available_pandits" \
  -H "Authorization: token $KEY:$SECRET" \
  --data-urlencode "puja_type=Satyanarayan Puja" \
  --data-urlencode "puja_date=2027-06-01" \
  --data-urlencode "start_time=10:00:00"

# Create and submit a booking (returns the booking name)
curl -X POST "$BASE/api/method/saitdesk.api.create_booking" \
  -H "Authorization: token $KEY:$SECRET" -H "Content-Type: application/json" \
  -d '{"puja_type":"Satyanarayan Puja","pandit":"PND-0001","puja_date":"2027-06-01",
       "start_time":"10:00:00","jajman_name":"Sita Rai","jajman_phone":"9800000001"}'
```

Responses are wrapped as `{"message": ...}`. Validation failures return HTTP 417 with the reason in `_server_messages`.

### Auto-generated REST

- `GET/POST /api/resource/<DocType>`
- `GET/PUT/DELETE /api/resource/<DocType>/<name>`

## Docs

- [Architecture](docs/ARCHITECTURE.md)
- [Learning log](docs/LEARNING_LOG.md)

## License

MIT

## Tests

Tests run on a separate throwaway site so demo data is never touched:

```bash
bench new-site saitdesk-test.localhost --install-app saitdesk
bench --site saitdesk-test.localhost set-config allow_tests true
bench --site saitdesk-test.localhost run-tests --app saitdesk
```

Covered: overlapping booking rejected (same pandit only), commission and net amount, cancelled booking frees the slot, past booking rejected.

## Roles and permissions

| Role | Access |
|---|---|
| SaitDesk Manager | Full access to Pandit, Puja Type, Puja Booking (including submit, cancel, amend) |
| Pandit | Read only. A User Permission limits them to their own Pandit record and therefore their own bookings |

Linking a Pandit to a User (`Pandit.user`) grants the Pandit role and creates the User Permission automatically (see `pandit.py`). Roles are exported as fixtures in `saitdesk/fixtures/role.json`.
