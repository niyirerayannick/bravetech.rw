# Bravetech Company Ltd - Phase 1

The public site shows the approved under-development page while the future Django site remains behind maintenance mode. The original `static/brand/logo.webp` remains untouched. The public header uses `static/brand/logo-white.webp`, an optimized transparent white cutout of the approved logo for the continuous `#024668` background. The brand tokens live in `assets/brand.css`; the orange circuit illustration and contact icons are inline SVG. The circuit signals and page content use lightweight CSS animation that stops for reduced-motion users.

The Under Development page uses the optimized transparent `static/brand/logo-white.webp` derivative of the approved white logo. Source Tailwind styles are compiled/minified by `npm run build`; HTMX is copied from its npm package to local `static/js/htmx.min.js`, and page scripts use `defer`. Production uses Django's compressed manifest storage and WhiteNoise. Fingerprinted static files are served with long-lived immutable caching and gzip (plus Brotli when available); HTML, admin, and contact form responses remain private/no-store.

## Local development

Create `.env` from `.env.example`, replace secrets, and keep `DB_ENGINE=postgres` for local Docker Compose development. Then run:

```powershell
docker compose up --build
```

The app runs on `http://127.0.0.1:8090` (or `WEB_PORT`). The entrypoint checks the database, runs migrations, and collects static files before Gunicorn starts.

For non-Docker local work with the bundled PostgreSQL service values, install deps and run:

```powershell
python -m pip install -r requirements.txt
npm ci
npm run build
python manage.py migrate
python manage.py runserver
```

SQLite is only for emergency/local debugging and is blocked when `DEBUG` is off unless `DJANGO_ALLOW_SQLITE=1` is explicitly set. The SQLite database and `.env` are ignored by Git.

## Database configuration

- Production uses `DATABASE_URL` as the primary configuration (Coolify managed PostgreSQL 18 resource, psycopg 3 driver).
- Local Docker Compose uses PostgreSQL 18 with discrete `POSTGRES_*` variables.
- `DB_CONN_MAX_AGE` (default `60`) enables persistent connections.
- `DB_CONN_HEALTH_CHECKS=True` prevents stale connections.
- No SQLite fallback is allowed in production.

## Contact messages

The public Get in touch button opens an HTMX modal. Valid submissions are saved as `Inquiry` records, then emailed to `CONTACT_RECIPIENT_EMAIL`. The email uses `DEFAULT_FROM_EMAIL` as its sender and the visitor's validated address as Reply-To. After the notification is accepted by SMTP, the visitor receives a branded receipt at their submitted email address. A successful notification shows a success message. If SMTP rejects the notification, the record is marked **Failed**, the visitor sees an honest failure notice, and staff can retry delivery with the **Retry email delivery** action in Django Admin. Receipt failures are logged separately and do not mark an already-delivered inquiry as failed. Duplicate and rate limits use the shared database cache; configure `CONTACT_RATE_LIMIT_COUNT` and `CONTACT_RATE_LIMIT_SECONDS` in the environment. Optional Cloudflare Turnstile requires both `TURNSTILE_SITE_KEY` and `TURNSTILE_SECRET_KEY`.

For Zoho SMTP, set `EMAIL_HOST_USER`, a dedicated app-specific `EMAIL_HOST_PASSWORD`, and the other `EMAIL_*` values from `.env.example` as private environment variables in Coolify. Confirm `hi@bravetech.rw` is an authorized sender alias for the authenticated `sales@bravetech.rw` account before using the sample `DEFAULT_FROM_EMAIL`. If it is not, use an authorized From address. Never commit SMTP credentials.

## Website settings and maintenance

Create a superuser with `python manage.py createsuperuser`, then edit **Website settings** in `/admin/`. There is one settings row, created by migration. It controls contact details, SEO, social links, uploaded logo and favicon, and maintenance behavior. The footer renders configured LinkedIn, Facebook, Instagram and GitHub links only when they point to an official HTTPS profile URL on the matching platform. Uploaded brand files are stored in `media/`; the Compose deployments preserve this directory in a named volume. Only the current logo and favicon are served by the application.

Maintenance is enabled by default. Anonymous visitors see the landing page, while superusers can view the underlying site. Admin, health, static, and selected brand media remain available. Changing settings takes effect without a restart because the shared database cache is invalidated on save. Set `FORCE_MAINTENANCE_MODE=1` to force maintenance regardless of the admin toggle; this environment override requires a container restart to change.

Use **Pre-launch (HTTP 200)** while establishing the company site. Switch to **Temporary maintenance (HTTP 503)** for later outages; that mode sets `Retry-After: 3600` and `noindex`. Maintenance responses use `Cache-Control: private, no-store` and `Vary: Cookie` so Cloudflare should not cache them. The original inquiry and corporate starter routes remain in the project for authorized development and become public only when maintenance is disabled.

## Coolify deployment (dedicated PostgreSQL 18)

Production uses a dedicated Coolify PostgreSQL database resource (not a bundled Compose database). `compose.coolify.yaml` contains only the `web` service and explicitly attaches to Coolify's pre-existing external `coolify` Docker network so it can reach the managed database. The PostgreSQL resource must also be attached to this same network. Do not publish the database port to the public internet; the app reaches it over the private Docker network.

1. In Coolify, create/provision a **PostgreSQL 18** database resource. Copy its **internal** connection URL for use by services in the same Coolify Docker network.
2. In the web app (Git based Docker Compose, file `compose.coolify.yaml`), set the environment variables listed below. Set `DATABASE_URL` to the database resource's internal URL, not a public URL. Do not set `POSTGRES_*` on the production app. Do not commit secrets.
3. Route `bravetech.rw` and `www.bravetech.rw` to the `web` service, internal port `8000`. Coolify's reverse proxy must overwrite the incoming `X-Forwarded-Proto` with the protocol used to reach the proxy; do not pass through a client-supplied value. Keep the app reachable only through the proxy.
4. Configure Cloudflare SSL/TLS mode **Full (strict)**, not Flexible, and point only website A/AAAA or CNAME records at the VPS. Keep one HTTPS redirect policy and, if canonicalizing `www`, make it match only `www.bravetech.rw` and redirect to `https://bravetech.rw` while preserving path and query. Do not configure an apex-to-apex redirect. Leave Zoho Mail MX, SPF, DKIM, and DMARC unchanged.
5. Deploy. The container checks DB connectivity, runs migrations, then collects static files before Gunicorn starts.
6. Verify `/healthz/`, landing page, admin login, contact form, and superuser bypass. Create the superuser in the Coolify web container terminal: `python manage.py createsuperuser`.

The app's startup connection check uses Django's active database connection (the host parsed from `DATABASE_URL`) and retries transient failures before applying migrations. Production startup fails immediately with a configuration error if `DATABASE_URL` is missing; there is no production SQLite or individual-variable fallback.

Website settings use Django's shared database cache, so settings invalidation is visible to all Gunicorn workers without extra services. Maintenance HTML, modal form responses, and contact submissions use no-store responses. Configure Cloudflare to respect those origin headers: do not use a blanket Cache Everything rule for `/`, `/admin/*`, or `/contact/*`; cache fingerprinted `/static/*` assets normally. The optional Turnstile verification is the only public-page integration that contacts an external service, and it is requested only when Turnstile keys are configured.

The production Compose file sets `TRUST_HTTPS_PROXY=1`, which makes Django trust the reverse proxy's sanitized `X-Forwarded-Proto: https` header, and defaults `DJANGO_SECURE_SSL_REDIRECT=1`. Both are runtime environment variables; production startup rejects HTTPS redirects if the proxy header is not trusted. `/healthz/` is exempt from the redirect for internal HTTP health checks. `MaintenanceModeMiddleware` does not redirect requests.

If production logs report that host `db` cannot be resolved, the running app is using a local Compose hostname. In the Coolify web container terminal, inspect the configured host without printing the secret URL:

```sh
python -c "from django.conf import settings; print(settings.DATABASES['default']['HOST'])"
```

If it prints `db`, replace `DATABASE_URL` with the PostgreSQL resource's internal connection URL. Confirm the app uses `compose.coolify.yaml`, both resources share the `coolify` network, then redeploy/rebuild the app. Do not expose the database publicly.

### Production environment variables (set in Coolify)

| Variable | Required | Value / notes |
|---|---|---|
| `DATABASE_URL` | yes | Coolify PostgreSQL **internal** URL. Example: `postgresql://USER:PASSWORD@HOST:5432/DBNAME` |
| `DJANGO_SECRET_KEY` | yes | Long random secret (`python -c "import secrets; print(secrets.token_urlsafe(64))"`) |
| `DJANGO_DEBUG` | yes | `0` |
| `DJANGO_ALLOWED_HOSTS` | yes | `bravetech.rw,www.bravetech.rw` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | yes | `https://bravetech.rw,https://www.bravetech.rw` |
| `DJANGO_SECURE_SSL_REDIRECT` | yes | `1` |
| `TRUST_HTTPS_PROXY` | yes | `1` |
| `DJANGO_HSTS_SECONDS` | recommended | `0` until HTTPS is verified end-to-end, then enable deliberately |
| `DB_CONN_MAX_AGE` | yes | `60` |
| `DB_CONN_HEALTH_CHECKS` | yes | `True` |
| `DB_SSLMODE` | optional | `prefer` (or as required by your Coolify DB) |
| `FORCE_MAINTENANCE_MODE` | optional | `0` (or `1` for emergency) |
| `COMPANY_ADDRESS` | optional | `Kigali, Rwanda` |
| `EMAIL_BACKEND` | yes | `django.core.mail.backends.smtp.EmailBackend` |
| `EMAIL_HOST` | yes | `smtppro.zoho.com` |
| `EMAIL_PORT` | yes | `587` |
| `EMAIL_USE_TLS` | yes | `True` |
| `EMAIL_USE_SSL` | yes | `False` |
| `EMAIL_HOST_USER` | yes | Zoho SMTP account (private) |
| `EMAIL_HOST_PASSWORD` | yes | Zoho app-specific password (private) |
| `EMAIL_TIMEOUT` | yes | `10` |
| `DEFAULT_FROM_EMAIL` | yes | `BraveTech Website <hi@bravetech.rw>` (must be authorized sender) |
| `CONTACT_RECIPIENT_EMAIL` | yes | `hi@bravetech.rw` |
| `CONTACT_RATE_LIMIT_COUNT` | optional | `3` |
| `CONTACT_RATE_LIMIT_SECONDS` | optional | `3600` |
| `TURNSTILE_SITE_KEY` | optional | Cloudflare Turnstile site key |
| `TURNSTILE_SECRET_KEY` | optional | Cloudflare Turnstile secret key |

### Data backup / migration plan (before switching production DB)

Do this before changing a live deployment to the new dedicated database:

1. **Freeze writes/maintenance window.** Enable maintenance mode and stop the web app.
2. **Back up current database.**
   - Existing SQLite: copy `db.sqlite3` and `media/` from the running volume/container to a secure location.
   - Existing PostgreSQL: `pg_dump --format=custom --no-owner --no-privileges "$DATABASE_URL" > bravetech-backup.dump` (or use Coolify DB backup).
3. **Provision target PostgreSQL 18** in Coolify and record its internal `DATABASE_URL` privately.
4. **Restore/migrate data.**
   - Same-engine PostgreSQL -> PostgreSQL: restore dump to the new DB (`pg_restore --clean --if-exists --no-owner --no-privileges --dbname="$NEW_DATABASE_URL" bravetech-backup.dump`), then run `python manage.py migrate`.
   - SQLite/other source -> PostgreSQL: `python manage.py dumpdata --natural-foreign --natural-primary -e contenttypes -e auth.Permission --indent 2 > data.json` on the old app, deploy new app against PostgreSQL 18, run `python manage.py migrate`, then `python manage.py loaddata data.json`.
5. **Verify.** Check admin login, Website Settings, inquiries, users, and media references. Confirm no new writes happened to old DB.
6. **Switch.** Point `DATABASE_URL` to the new Coolify DB, deploy, keep backup until sign-off.
7. **Rollback.** If verification fails, restore old `DATABASE_URL`/volume snapshot and redeploy previous release.

Never commit database credentials, dumps, or `.env` files.

## Validation

Run before/after deployment:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --plan
python manage.py test
```

For production DB connectivity after setting env vars: `python manage.py check --database default`. The Docker entrypoint runs this check before migrations. Live Coolify/Zoho/Cloudflare credentials and VPS container runtime were not exercised from this workspace.

For HTTPS troubleshooting, verify in the running web container that the runtime settings report `SECURE_SSL_REDIRECT=True` and `SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO', 'https')`. In Cloudflare, remove any redirect rule that sends `https://bravetech.rw` to itself; a `www` canonical redirect must match only the `www.bravetech.rw` host. A `Location` header pointing to the same HTTPS URL from Cloudflare indicates an edge rule, while the same redirect from Gunicorn indicates Django did not receive a trusted HTTPS-forwarded request.
