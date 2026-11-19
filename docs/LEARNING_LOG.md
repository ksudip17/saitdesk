# Learning Log

One short section per milestone: what I built, which Frappe component, the Node equivalent, what surprised me.

## M1: Environment and bench

**What I built:** a working Frappe v16 bench with the site `saitdesk.localhost` and the app `saitdesk` installed, served by `bench start`.

**Frappe components:** bench (CLI and workspace), site, app, `common_site_config.json`, `site_config.json`, Procfile.

**Node equivalent:** bench is like npm plus pm2 plus a monorepo root. A site is a tenant with its own database. An app is like an npm package of backend code.

**What surprised me:**
- v16 needs exactly Python 3.14 and Node 24 or newer. I confirmed this in the `version-16` branch files, not from blog posts, which disagreed.
- My machine had an old MySQL on port 3306 and leftover Homebrew MySQL 9 data. MariaDB had to run on port 3307.
- `mysqlclient` had linked to the MySQL 9 client library, which cannot use MariaDB's `mysql_native_password` login. I rebuilt it against `mariadb-connector-c`.
- `bench start` is several processes (web, socketio, worker, scheduler, two Redis, watcher), not one server.
- `bench new-app` runs `git init` for you.

## M2: Git and docs

**What I built:** git repo in `apps/saitdesk`, README, ARCHITECTURE and this log.

**Frappe component:** the app folder is the unit that gets versioned. The bench itself is not committed.

**Node equivalent:** committing a package, not the whole workspace.

## M3: Master DocTypes

**What I built:** three DocTypes. Samagri Item (child table), Pandit (naming series `PND-.####`), Puja Type (named by `puja_name`, owns a `default_samagri` child table).

**Frappe components:** DocType JSON, Child Table (`istable: 1`), Link field, `autoname`, naming series, `bench migrate`, auto-generated REST under `/api/resource/<DocType>`.

**Node equivalent:** a Prisma model plus Express CRUD routes plus an admin UI, all produced from one JSON file.

**What surprised me:**
- Each DocType is a folder with `.json` (schema), `.py` (controller) and `__init__.py`. Migrate syncs the JSON into a table named `tab<DocType>`.
- Posting a Puja Type with a nested `default_samagri` list saved the child rows in one request. Child rows get `parent`, `parenttype` and `idx` columns.
- `/api/resource` needs a logged in session. Every call went through the same permission system as the UI.
- Pandit `user` is a Link to User, which sets up permissions later.

## M4: Puja Booking (submittable DocType)

**What I built:** `Puja Booking` with naming series `SAIT-.YYYY.-.####`, links to Puja Type and Pandit, a `samagri` child table, amount fields, `status`, and `amended_from`. `is_submittable` is on.

**Frappe components:** submittable DocType, `docstatus` (0 draft, 1 submitted, 2 cancelled), naming series, `amended_from`, `read_only` fields, `track_changes`.

**Node equivalent:** my PanditBaje booking state machine, except Frappe supplies the lock after submit and the submit, cancel, amend transitions. I only add logic to them.

**What surprised me:**
- Submit is just a change of `docstatus` from 0 to 1 (REST: `PUT {"docstatus": 1}`).
- Editing a submitted booking fails with `UpdateAfterSubmitError`: the lock is enforced by the framework.
- Cancel then amend creates a new draft named `SAIT-2026-0001-1`, linked by `amended_from`. The old record stays as history.
- `status` stays "Draft" after submit until the controller sets it (M5).

## M5: Controller logic and concurrency

**What I built:** `puja_booking.py` with `validate` (end time, past-date block, default samagri copy, commission and net, overlap check), `on_submit` (status Confirmed) and `on_cancel` (status Cancelled, slot freed because the overlap query ignores `docstatus = 2`).

**Frappe components:** controller hooks, `frappe.throw`, `frappe.db.get_value(for_update=True)`, `frappe.db.sql`, per-request transaction, `db_set`.

**Node equivalent:** a service layer inside a Prisma `$transaction` using `SELECT ... FOR UPDATE`.

**What surprised me (and what I proved with parallel requests):**
- A plain check-then-save race is real: two edits moving different drafts to the same slot both saved, giving a double booking.
- Locking only the Pandit row was NOT enough. MariaDB runs REPEATABLE READ, so the later plain SELECT read an old snapshot. The overlap query itself must be a locking read (`FOR UPDATE`).
- Frappe locks a document's own row before validate, so two requests can deadlock. The loser is rolled back, so there is no corruption, and I turn it into a friendly "try again" error.
- Concurrent creates were already serialised by the naming series row, which is accidental protection that edits and moves do not get.
- Cancelled bookings free the slot automatically, because the check ignores `docstatus = 2`.

## M6: Whitelisted API

**What I built:** `saitdesk/api.py` with `get_available_pandits` (GET) and `create_booking` (POST only, inserts then submits).

**Frappe components:** `@frappe.whitelist()`, `/api/method/<dotted.path>`, session login, token auth (`api_key:api_secret`), `frappe.get_list`, `frappe.throw`.

**Node equivalent:** Express route handlers plus auth middleware, where the URL is just the Python module path.

**What surprised me:**
- A function is private until whitelisted, and the URL mirrors the module path.
- Return values are wrapped in `{"message": ...}`.
- Declaring required args without defaults gives a raw TypeError, so I default them to None and validate with a helper for a clean 417 message.
- `allow_guest` is off, and an unauthenticated call returns 403.

## M7: Roles and permissions

**What I built:** roles `SaitDesk Manager` and `Pandit`, role permissions in each DocType JSON, a `Pandit.on_update` hook that grants the role and creates a User Permission, and the roles exported as fixtures.

**Frappe components:** Role, DocType permission rules, User Permission, fixtures in `hooks.py`, `frappe.get_list` vs `frappe.get_all`.

**Node equivalent:** RBAC middleware plus a per-user `where` filter, except here both are data, and the filter applies to every query automatically.

**What I proved by logging in as each user:**
- pandit1 sees only their booking. Opening pandit2's booking returns 403.
- The Pandit list for pandit1 contains only PND-0001, because a User Permission on Pandit filters every DocType that links to Pandit.
- Pandit users get 403 on create and delete.
- The same `get_available_pandits` API returns different data per user because it uses `get_list`.

**Notes:** `get_all` ignores permissions, so it is only safe in trusted server code. Raw SQL (like our overlap check) also bypasses permissions, which is what we want there so a Pandit's own view can never hide a real clash.

## M9a: Tests

**What I built:** four `IntegrationTestCase` tests in `test_puja_booking.py`: overlap rejected, commission and net amount, cancel frees the slot, past booking rejected.

**Frappe components:** `IntegrationTestCase` (v16 name of `FrappeTestCase`), `bench run-tests`, `allow_tests` site flag.

**Node equivalent:** Jest integration tests against a real test database.

**What surprised me:**
- In v16 `FrappeTestCase` is only a deprecated alias for `IntegrationTestCase`.
- Frappe refuses to run tests until the site sets `allow_tests`, so I made a separate `saitdesk-test.localhost` site to keep demo data safe.
- The database rolls back after the whole class, not after each test, so a unique-named record (Puja Type) created in `setUp` collided on the second test. I made the name unique per test.
- I proved the tests have teeth by breaking the controller on purpose (cancelled still blocking, wrong commission formula): the matching test failed each time.
