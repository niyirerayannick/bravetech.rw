# Bravetech Company Ltd — Phase 1

The public site shows the approved under-development page while the future Django site remains behind maintenance mode. The original `static/brand/logo.webp` remains untouched. The public header uses `static/brand/logo-white.svg`, a transparent white cutout of those exact pixels for the continuous `#024668` background. The brand tokens live in `assets/brand.css`; the orange circuit illustration and contact icons are inline SVG. The circuit signals and page content use lightweight CSS animation that stops for reduced-motion users.

## Local development

Create `.env` from `.env.example`, replace the Django secret, and set `DB_ENGINE=sqlite` and `DJANGO_DEBUG=1`. Then run:

```powershell
python -m pip install -r requirements.txt
npm ci
npm run build
python manage.py migrate
python manage.py runserver
```

The SQLite database and `.env` are ignored by Git. Run tests with `python manage.py test`.

## Contact messages

The public Get in touch button opens an HTMX modal. Valid submissions are saved as `Inquiry` records, then emailed to `CONTACT_RECIPIENT_EMAIL`. The email uses `DEFAULT_FROM_EMAIL` as its sender and the visitor's validated address as Reply-To. A successful delivery shows a success message. If SMTP fails, the record is marked **Failed**, the visitor sees an honest failure notice, and staff can retry delivery with the **Retry email delivery** action in Django Admin. Duplicate and rate limits use the shared database cache; configure `CONTACT_RATE_LIMIT_COUNT` and `CONTACT_RATE_LIMIT_SECONDS` in the environment. Optional Cloudflare Turnstile requires both `TURNSTILE_SITE_KEY` and `TURNSTILE_SECRET_KEY`.

For Zoho SMTP, set `EMAIL_HOST_USER`, a dedicated app-specific `EMAIL_HOST_PASSWORD`, and the other `EMAIL_*` values from `.env.example` as private environment variables in Coolify. Confirm `hi@bravetech.rw` is an authorized sender alias for the authenticated `sales@bravetech.rw` account before using the sample `DEFAULT_FROM_EMAIL`. If it is not, use an authorized From address. Never commit SMTP credentials.

## Website settings and maintenance

Create a superuser with `python manage.py createsuperuser`, then edit **Website settings** in `/admin/`. There is one settings row, created by migration. It controls contact details, SEO, social links, uploaded logo and favicon, and maintenance behavior. The footer renders configured LinkedIn, Facebook, Instagram and GitHub links only when they point to an official HTTPS profile URL on the matching platform. Uploaded brand files are stored in `media/`; the Compose deployments preserve this directory in a named volume. Only the current logo and favicon are served by the application.

Maintenance is enabled by default. Anonymous visitors see the landing page, while superusers can view the underlying site. Admin, health, static, and selected brand media remain available. Changing settings takes effect without a restart because the shared database cache is invalidated on save. Set `FORCE_MAINTENANCE_MODE=1` to force maintenance regardless of the admin toggle; this environment override requires a container restart to change.

Use **Pre-launch (HTTP 200)** while establishing the company site. Switch to **Temporary maintenance (HTTP 503)** for later outages; that mode sets `Retry-After: 3600` and `noindex`. Maintenance responses use `Cache-Control: private, no-store` and `Vary: Cookie` so Cloudflare should not cache them. The original inquiry and corporate starter routes remain in the project for authorized development and become public only when maintenance is disabled.

## Coolify deployment

An ignored local `coolify.env` file contains the complete application variable set with freshly generated Django and PostgreSQL secrets. Use it only for a new deployment; if an existing PostgreSQL volume or Django installation already has credentials, keep those existing values. Fill in `EMAIL_HOST_PASSWORD` with a Zoho app-specific password before enabling live contact delivery. Leave both Turnstile keys blank unless you configure Turnstile.

1. Commit and push the repository. In Coolify, create a Git based Docker Compose application using `compose.coolify.yaml`.
2. Set private `DJANGO_SECRET_KEY` and `POSTGRES_PASSWORD` environment variables. Generate the secret with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Keep the database password stable for the existing volume.
3. Route `bravetech.rw` and `www.bravetech.rw` to the `web` service, internal port `8000`. Enable HTTPS and HTTP to HTTPS redirect. Ensure the reverse proxy overwrites `X-Forwarded-Proto`; the Coolify Compose file enables Django proxy trust and HTTPS redirect.
4. Configure Cloudflare Full (strict) TLS and point only website A/AAAA or CNAME records at the VPS. Leave Zoho Mail MX, SPF, DKIM, and DMARC unchanged. Bypass Cloudflare caching for HTML and admin paths; the app sends no-store on maintenance responses.
5. Deploy. The container runs migrations and static collection before Gunicorn starts. Check `/healthz/`, the landing page, brand assets, admin login, and superuser bypass. Create the superuser from the Coolify web container terminal with `python manage.py createsuperuser`.

The Coolify Compose file keeps PostgreSQL internal and persists both database and uploaded brand files. Back up these volumes. Keep `DJANGO_HSTS_SECONDS=0` until HTTPS works end to end; then enable HSTS deliberately.

For a host reverse proxy outside Coolify, `compose.yaml` binds the web service to localhost port 8090 by default. Set production values in the ignored `.env` and route the host proxy to that port.

## Validation

`python manage.py migrate`, `python manage.py makemigrations --check --dry-run`, 15 tests, static collection, frontend compilation, and both Compose configuration checks passed locally. Browser captures verified desktop and mobile modal layout, Escape dismissal, and no horizontal overflow. `check --deploy` reports only that HSTS is unset pending verified HTTPS. The local Docker engine is unavailable, so container startup and PostgreSQL migrations still need validation on the VPS. Live Zoho delivery and the sender alias remain unverified until SMTP credentials are configured. No live server, Cloudflare, or Zoho Mail configuration was changed.
