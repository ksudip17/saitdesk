# SaitDesk Interview Notes

## 60 second pitch

SaitDesk is a puja booking and Pandit scheduling app I built on Frappe v16. A Jajman books a Puja Type with a Pandit for a date and time. The system calculates the end time from the puja duration, copies the default samagri list, calculates the commission, and blocks double booking of the same Pandit. Bookings are submittable (Draft, Confirmed, Cancelled). I exposed two whitelisted APIs for a React frontend, set up role based permissions so a Pandit only sees their own bookings, and wrote integration tests. The part I am proudest of is the concurrency fix: I reproduced a real double booking race with two parallel requests and fixed it with row locks.

## What Frappe gave me for free vs what I wrote (compared to Express)

| Need | Express + Prisma | Frappe | Did I write it? |
|---|---|---|---|
| Tables and migrations | Prisma schema + migrate | DocType JSON + `bench migrate` | JSON only |
| CRUD REST API | routes + controllers | `/api/resource/<DocType>` | No |
| Admin UI forms and lists | build it yourself | auto generated Desk | No |
| Auth, sessions, users | passport/JWT | built in | No |
| Roles and permissions | middleware | DocType permissions + User Permissions | JSON + 1 small hook |
| Audit trail | manual | `track_changes` | One flag |
| Naming series | manual | `autoname` | One field |
| Business rules | service layer | controller `validate` | Yes |
| Custom endpoints | route handlers | `@frappe.whitelist()` | Yes |
| Background jobs | cron / BullMQ | `scheduler_events` | Planned |

## 10 likely questions with short answers

**1. What is a DocType?**
A DocType is the schema plus behaviour of one entity. It is a JSON file (fields, permissions) and a Python controller class. Frappe creates the table `tab<DocType>`, the form UI and the REST API from it. In Express terms: Prisma model + routes + admin screen in one definition.

**2. What is docstatus?**
It is a number on submittable documents: 0 = Draft, 1 = Submitted, 2 = Cancelled. After submit the document is locked (editing raises `UpdateAfterSubmitError`). To change it you cancel and then amend, which creates a new copy named with a `-1` suffix.

**3. What are controller hooks?**
Methods on the Document class that Frappe calls during the lifecycle: `validate` (before every save), `on_update`, `on_submit`, `on_cancel`. I put the business rules in `validate` (overlap check, commission, past date check). `on_submit` and `on_cancel` set the status.

**4. What is hooks.py?**
The app level config file. It registers things like `doc_events` (hooks on other apps' DocTypes), `scheduler_events` (cron jobs), `fixtures` (data exported with the app), and asset includes. In Express terms: app wiring, like registering middleware and cron.

**5. What does `@frappe.whitelist()` do?**
It exposes a Python function as an HTTP endpoint at `/api/method/<dotted.path>`. Without it the function cannot be called from outside. By default it requires a logged in user (`allow_guest` is off). I used `methods=["POST"]` for `create_booking`. The response is wrapped as `{"message": ...}`.

**6. `frappe.get_list` vs `frappe.get_all`?**
`get_list` respects the current user's permissions and User Permissions. `get_all` ignores them. Raw SQL also ignores them. So I use `get_list` for user facing APIs, and I must be careful with `get_all` and `frappe.db.sql`.

**7. How do roles and permissions work here?**
Role permissions are set per DocType in the JSON (read, write, submit, cancel). I have `System Manager`, `SaitDesk Manager` (full) and `Pandit` (read only). On top of that, a User Permission links a Pandit user to their own Pandit record, so Frappe filters every DocType linking to Pandit, which means a Pandit sees only their own bookings.

**8. How did you stop double booking? (transactions and locking)**
Two requests can both pass the overlap check before either saves (check then act race). I proved it with two parallel curl requests. Fix: lock the Pandit row with `for_update=True` and run the overlap query itself with `FOR UPDATE`. MariaDB uses REPEATABLE READ, so a plain read can see a stale snapshot, which is why the overlap query must also lock. A deadlock raises `QueryDeadlockError`, which I catch and turn into a friendly "try again". Frappe also wraps each request in one transaction: commit at the end, rollback on any exception.

**9. What does `bench migrate` do?**
It syncs the DocType JSON files to the database: creates or alters the `tab<DocType>` tables, runs patches, and updates fixtures. In Prisma terms: `prisma migrate deploy`, but it reads the JSON as the source of truth.

**10. Child table vs Link field?**
A Link field points to another independent record (Puja Booking to Pandit). A Child Table (`istable: 1`) holds rows owned by a parent (Samagri Item rows inside a booking or a Puja Type). Child rows have `parent`, `parenttype` and `idx`, and are saved and deleted with the parent. Link = foreign key. Child table = one to many owned rows.

## Extra questions they may ask

**What is the difference between a site and an app?** An app is code (in `apps/`). A site is a tenant with its own database and config (`sites/<name>/site_config.json`). One app can be installed on many sites.

**What is bench?** The workspace manager CLI: creates the environment, installs apps, creates sites, runs `bench start` (web, socketio, worker, scheduler, Redis).

**`frappe.throw` vs raising an exception?** `frappe.throw` raises `ValidationError`, returns a clean message to the UI (HTTP 417) and rolls back. A raw exception returns a 500.

**What are fixtures?** Data exported with the app so other sites get it. I export the two Roles with `bench export-fixtures`.

**How do you test?** `IntegrationTestCase` (v16 name, `FrappeTestCase` is a deprecated alias). Tests need `allow_tests` on the site, so I used a separate test site. I checked the tests by breaking the code on purpose and watching the right test fail.

**Session auth vs token auth?** Session: login cookie, good for the browser. Token: `Authorization: token api_key:api_secret`, good for scripts and Postman.

## Honest limitations and next steps

- No scheduler reminder or earnings report yet (planned).
- No React page yet (planned). It would need CORS config and session or token auth.
- Commission is a flat percent per booking, no tiering.
- The locking approach relies on MariaDB row locks, so it is correct for one database but not a distributed design.
- Test coverage is the booking controller only, not the API layer or permissions.
