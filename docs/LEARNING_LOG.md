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
