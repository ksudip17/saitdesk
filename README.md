# SaitDesk

Puja booking and Pandit scheduling, built on the Frappe Framework.

"Sait" (साइत) is the auspicious time fixed for a ritual in Nepal. SaitDesk lets a family (Jajman) book a Pandit for a puja at a date and time. It calculates the end time, copies the default ritual items (samagri), works out the commission and the Pandit's net amount, and prevents overlapping bookings for the same Pandit.

I built this project to learn Frappe as a Node.js developer. A comparison with Express + Prisma is on my blog: [A Node.js Developer Learns Frappe: DocTypes vs Express + Prisma](https://khatiwadasudip.com.np/blog/frappe-doctypes-vs-express-prisma).

## Features

- Master data: Pandits, Puja Types and their default Samagri items
- Submittable Puja Booking: Draft, Submitted (Confirmed) and Cancelled
- Automatic end time from the puja duration
- Commission and net payout calculation
- Overlap check with row locking, so two parallel requests cannot book the same Pandit slot
- Two whitelisted APIs for a frontend: available Pandits and booking creation
- Roles and permissions: a Pandit user sees only their own bookings
- Pandit Earnings report: bookings, dakshina, commission and net amount per Pandit for confirmed bookings in a date range (this month by default)
- Email reminder to the Pandit at 18:00 for the next day's confirmed bookings, sent once per booking
- React booking page for local development
- Integration tests for booking rules, permissions, reminders and concurrent edits, run by GitHub Actions

## Architecture

```mermaid
flowchart LR
    Client["Client<br/>(Desk UI / Postman / React app)"]

    subgraph Frappe["Frappe Framework"]
        REST["/api/resource/&lt;DocType&gt;<br/>auto-generated CRUD"]
        API["/api/method/saitdesk.api.*<br/>whitelisted methods"]
        Perm["Roles + User Permissions"]
        Ctrl["Puja Booking controller<br/>validate / on_submit / on_cancel"]
    end

    DB[("MariaDB<br/>tabPandit, tabPuja Type,<br/>tabPuja Booking, tabSamagri Item")]

    Client --> REST
    Client --> API
    REST --> Perm
    API --> Perm
    Perm --> Ctrl
    Ctrl -->|"one transaction per request<br/>row lock + overlap check"| DB
```

### Data model

```mermaid
erDiagram
    PANDIT ||--o{ PUJA_BOOKING : "is booked in"
    PUJA_TYPE ||--o{ PUJA_BOOKING : "defines"
    PUJA_TYPE ||--o{ SAMAGRI_ITEM : "default samagri (child table)"
    PUJA_BOOKING ||--o{ SAMAGRI_ITEM : "booking samagri (child table)"

    PANDIT {
        string name
        bool is_active
    }
    PUJA_TYPE {
        string puja_name
        int duration_minutes
        decimal base_dakshina
    }
    PUJA_BOOKING {
        string jajman_name
        string jajman_phone
        string address
        date puja_date
        time start_time
        time end_time
        decimal dakshina
        decimal commission_percent
        int docstatus
    }
    SAMAGRI_ITEM {
        string item_name
        float qty
    }
```

| DocType | Type | Purpose |
|---|---|---|
| Pandit | Master | A priest who can be booked |
| Puja Type | Master | A ritual with its duration, base dakshina and default samagri |
| Samagri Item | Child table | Ritual items, used inside Puja Type and Puja Booking |
| Puja Booking | Transaction, submittable | One booking of a Pandit for a puja at a date and time |

### Booking flow

```mermaid
sequenceDiagram
    participant C as Client
    participant A as create_booking (API)
    participant V as validate()
    participant D as MariaDB

    C->>A: POST /api/method/saitdesk.api.create_booking
    A->>V: booking.insert()
    V->>V: set end time, block past dates,<br/>copy samagri, calculate amounts
    V->>D: lock Pandit row (FOR UPDATE)
    V->>D: overlap query (FOR UPDATE)
    alt slot is free
        A->>A: booking.submit() -> status Confirmed
        A-->>C: booking name
    else overlap found
        V-->>C: error, request rolled back
    end
```

### How double-booking is prevented

1. `validate()` runs before every save.
2. It locks the Pandit's row with `for_update=True`, so a second request for the same Pandit waits.
3. It then checks for any booking of that Pandit on the same date whose time overlaps, using `SELECT ... FOR UPDATE`.
4. Frappe runs each request in one database transaction. An error rolls everything back.

Notes:
- This protects bookings created through the app. Direct database writes skip `validate()`.
- Draft bookings also reserve their slot (`docstatus < 2`). Cancelling a booking frees it.
- A combined index on `(pandit, puja_date)` is forced on the overlap query, so it scans only that Pandit's bookings for the date.

## API

Both methods need a logged-in user.

| Method | Path | Purpose |
|---|---|---|
| GET or POST | `/api/method/saitdesk.api.get_available_pandits` | Active Pandits with no overlapping booking for a puja type, date and start time |
| POST | `/api/method/saitdesk.api.create_booking` | Creates and submits a booking, returns its name |

Authentication:
- Browser: session cookie from `POST /api/method/login`
- Scripts and Postman: header `Authorization: token <api_key>:<api_secret>` (generate keys on the User form, API Access section)

Example:

```bash
curl -X POST "http://saitdesk.localhost:8000/api/method/saitdesk.api.create_booking" \
  -H "Authorization: token $KEY:$SECRET" \
  -H "Content-Type: application/json" \
  -d '{"puja_type": "Satyanarayan Puja", "pandit": "<pandit-id>", "puja_date": "2027-01-15", "start_time": "09:00:00", "jajman_name": "Test User", "jajman_phone": "9800000000", "address": "Test Address"}'
```

## Roles and permissions

| Role | Access |
|---|---|
| System Manager | Full access |
| SaitDesk Manager | Full access to SaitDesk DocTypes |
| Pandit | Read only, and only their own bookings (a User Permission, plus permission hooks in `permissions.py` if it is missing) |

Roles are shipped as fixtures.

## Tests

| File | Covers |
|---|---|
| `saitdesk/saitdesk/doctype/puja_booking/test_puja_booking.py` | Overlap rejection, commission, cancellation freeing the slot, past dates, zero dakshina, commission limit |
| `saitdesk/test_concurrency.py` | Two concurrent edits cannot take the same slot |
| `saitdesk/test_permissions.py` | Linking a user to a Pandit, and Pandits seeing only their own records |
| `saitdesk/test_tasks.py` | Reminders sent once, only for tomorrow's confirmed bookings |

GitHub Actions runs these tests and the React build on every pull request and on pushes to `main`.

```bash
bench --site <test-site> set-config allow_tests true
bench --site <test-site> run-tests --app saitdesk
```

Use a separate test site.

## Local setup

Requires a Frappe v16 bench.

```bash
bench init frappe-bench --frappe-branch version-16 --python python3.14
cd frappe-bench
bench new-site saitdesk.localhost
bench get-app https://github.com/ksudip17/saitdesk.git --branch main
bench --site saitdesk.localhost install-app saitdesk
bench start
```

Open http://saitdesk.localhost:8000 and log in as `Administrator` with the password you chose during `new-site`. The app ships no demo data, so create a Pandit and a Puja Type first.

## Reminders

The reminder job needs the Frappe scheduler running and an outgoing Email Account configured. Each Pandit also needs a linked, enabled user with an email address.

## React booking page

A small Vite app in `frontend/` for local development. With `bench start` running:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and log in as `Administrator` or a SaitDesk Manager. The dev server forwards `/api` to port 8000 for `saitdesk.localhost` (set `FRAPPE_SITE` to use another site). Production hosting is not set up.

## Tech stack

Frappe Framework v16, Python, MariaDB, Redis (Frappe background jobs).

## Author

Sudip Khatiwada · [khatiwadasudip.com.np](https://khatiwadasudip.com.np) · [github.com/ksudip17](https://github.com/ksudip17)
