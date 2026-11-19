# SaitDesk

Puja booking and Pandit scheduling, built on the Frappe framework (v16).

"Sait" (साइत) is the auspicious time fixed for a ritual in Nepal. A family (Jajman) books a Pandit for a Puja at a date and time. A Pandit can never be double-booked. Each booking carries the required Samagri (ritual items), a dakshina amount, and a platform commission.

> Status: work in progress. The sections below say what is built and what is planned.

## Features

| Feature | Frappe component | Status |
|---|---|---|
| Pandit, Puja Type, Samagri Item masters | DocType, Child Table | Done |
| Puja Booking with approval lifecycle | Submittable DocType (docstatus 0/1/2) | Done (schema), logic in M5 |
| No double booking of a Pandit | Controller `validate` + row lock | Planned |
| Commission and net payout calculation | Controller | Planned |
| Booking API for a React frontend | Whitelisted methods | Planned |
| Roles: SaitDesk Manager, Pandit | Roles, User Permissions, fixtures | Planned |
| Daily reminder for tomorrow's bookings | Scheduler event | Planned |
| Pandit Earnings report | Script Report | Planned |
| Automated tests | FrappeTestCase | Planned |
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

Planned. Endpoints will be documented here as they are built, with `curl` examples:

- `GET /api/resource/<DocType>`: auto-generated REST for every DocType
- `POST /api/method/saitdesk.api.get_available_pandits`
- `POST /api/method/saitdesk.api.create_booking`

## Docs

- [Architecture](docs/ARCHITECTURE.md)
- [Learning log](docs/LEARNING_LOG.md)
- Interview notes: added at the end of the project

## License

MIT
