# Django Deployment Checklist

This checklist describes the Django application in `django_store`. It does not deploy the application automatically.

## Alwaysdata

Alwaysdata runs Python WSGI sites with uWSGI. Do not use Django's `runserver` or start Gunicorn as the site process.

1. Create an Alwaysdata account and connect over SSH (`ssh [account]@ssh-[account].alwaysdata.net`). Clone or upload the repository to a private account directory such as `~/toko-fr`; do not put the source, `.env`, database, or uploads in a public static-files directory.
2. In **Environment > Python**, select a Python version supported by Alwaysdata and Django 5.2 (Python 3.10 or newer).
3. Create an isolated environment and install the project dependencies:

   ```sh
   cd ~/toko-fr
   python -m venv .venv
   . .venv/bin/activate
   python -m pip install --upgrade pip
   python -m pip install -r requirements-python.txt
   ```

4. In **Databases > PostgreSQL**, create a database and a database user with full access to it. Copy the assigned connection details into a `DATABASE_URL` environment variable in the site's configuration. Use the host `postgresql-[account].alwaysdata.net`, port `5432`, and URL-encode special characters in the database password. The production settings require an encrypted database connection.
5. In **Web > Sites > Add a site**, add the hostname and choose **Python WSGI**. Configure:
   - **Application path:** `/home/[account]/toko-fr/django_store/config/wsgi.py`
   - **Working directory:** `/home/[account]/toko-fr/django_store`
   - **Virtualenv directory:** `/home/[account]/toko-fr/.venv`
   - **Python version:** the same version selected in **Environment > Python**
   - **Environment variables:** at minimum `DJANGO_SECRET_KEY` (a unique random value), `DJANGO_DEBUG=false`, `DJANGO_ALLOWED_HOSTS` (comma-separated hostnames), and `DATABASE_URL`

   Add `API_KEY`, `COST_API_KEY`, `SHIPPING_FEE`, and the `RECAPTCHA_*` variables when those features are enabled. Configure `EMAIL_*` settings if password-reset email must be delivered. Store secrets in the Alwaysdata site configuration, not in Git or a shared `.env` file.
6. Run migrations and collect static files over SSH:

   ```sh
   cd ~/toko-fr
   . .venv/bin/activate
   cd django_store
   python manage.py migrate
   python manage.py collectstatic --no-input
   python manage.py createsuperuser
   ```

   Run `createsuperuser` only once, when an administrator account is needed.
7. Restart the site from **Web > Sites** after changing its configuration or deploying code. Static assets are collected to `django_store/staticfiles` and served by the configured WhiteNoise middleware.
8. Confirm the site uses HTTPS, then test login, admin access, checkout, API authorization, and password reset. Alwaysdata automatically provisions HTTPS certificates after the hostname points to its servers.

**Uploads need separate production planning:** this project stores uploaded files locally, and `config/urls.py` exposes `/media/` only when `DEBUG` is enabled. Do not enable public serving for payment proofs. Configure persistent media storage and authenticated delivery for private payment files before relying on uploads in production.

See Alwaysdata's official guides for [Python WSGI configuration](https://help.alwaysdata.com/en/docs/web-hosting/languages/python/configuration/), [adding a site](https://help.alwaysdata.com/en/docs/web-hosting/sites/add-a-site/), [PostgreSQL](https://help.alwaysdata.com/en/docs/web-hosting/databases/postgresql/), [SSH](https://help.alwaysdata.com/en/docs/web-hosting/remote-access/ssh/), and [HTTPS certificates](https://help.alwaysdata.com/en/docs/web-hosting/sites/ssl-tls/lets-encrypt/).

## Render

1. Push the repository to GitHub and create a Render PostgreSQL database and Web Service in the same region.
2. Leave **Root Directory** empty. Use `pip install -r requirements-python.txt && python django_store/manage.py collectstatic --no-input` as the build command and `gunicorn --chdir django_store config.wsgi:application` as the start command.
3. Set `DATABASE_URL` to the PostgreSQL database's internal connection URL. Set `DJANGO_SECRET_KEY` to a unique secret, `DJANGO_DEBUG=false`, and `DJANGO_ALLOWED_HOSTS` to the service's `*.onrender.com` hostname.
4. Configure production media storage and delivery before relying on uploads. `config/urls.py` serves media only when `DEBUG` is enabled; a persistent disk preserves files but does not serve them. Keep payment proofs private and restrict access.
5. After the first deployment, run `python django_store/manage.py migrate` in the service shell. Create an administrator with `python django_store/manage.py createsuperuser`.
6. If the application sends email or calls external shipping APIs, configure the corresponding `EMAIL_*`, `API_KEY`, and `COST_API_KEY` environment variables in Render. Do not copy `.env` or its secrets into the repository.

## Requirements

- Python 3.10 or newer
- A supported production WSGI/ASGI host
- HTTPS, persistent media storage, and a production media delivery strategy
- A production database configured in `django_store/config/settings.py`

## Prepare the application

1. Keep the repository outside the public document root. Do not expose `.env`, the database file, or uploaded media through an unprotected web directory.
2. From the repository root, install dependencies with `python -m pip install -r requirements-python.txt`.
3. Configure `DJANGO_SECRET_KEY` with a unique random secret, set `DJANGO_DEBUG=false`, and list the hostnames in `DJANGO_ALLOWED_HOSTS`.
4. Set `API_KEY` and `COST_API_KEY` when using the transaction API and Komerce/RajaOngkir endpoints. Never commit or expose these values.
5. Back up existing data. The Django schema is separate; migrations do not import the former application's database.
6. Change to `django_store/`, run `python manage.py migrate`, and create an administrator with `python manage.py createsuperuser`.
7. From `django_store/`, run `python manage.py collectstatic` and configure the host to serve collected static files. Configure persistent private storage for payment proof, profile, and product uploads.
8. Serve the project with the hosting provider's production WSGI/ASGI server. Do not use Django's `runserver` in production.
9. Verify sign-in, registration, checkout, admin access, and API authorization after deployment.
10. Configure database backups, log rotation, and a process for rotating API/provider credentials.

SQLite is configured by default for local development. Review the database, media storage, HTTPS, and backup configuration before production use. Do not share `.env`, database credentials, API keys, or administrator credentials when requesting deployment help.
