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

**Uploads need separate production planning:** without a configured object store, this project stores uploads locally, and `config/urls.py` exposes `/media/` only when `DEBUG` is enabled. Do not enable public serving for payment proofs. Configure persistent media storage before relying on uploads in production.

See Alwaysdata's official guides for [Python WSGI configuration](https://help.alwaysdata.com/en/docs/web-hosting/languages/python/configuration/), [adding a site](https://help.alwaysdata.com/en/docs/web-hosting/sites/add-a-site/), [PostgreSQL](https://help.alwaysdata.com/en/docs/web-hosting/databases/postgresql/), [SSH](https://help.alwaysdata.com/en/docs/web-hosting/remote-access/ssh/), and [HTTPS certificates](https://help.alwaysdata.com/en/docs/web-hosting/sites/ssl-tls/lets-encrypt/).

## Vercel with Blob media

Vercel Functions have a read-only application filesystem. This project uses Vercel Blob for persistent media when both store IDs are configured. Create **two stores** in the Vercel project's **Storage** tab:

1. Create a **public** Blob store for product photos, gallery photos, and profile media. Connect it to the project with the environment-variable prefix `PUBLIC_BLOB`. If an existing public store uses Vercel's default `BLOB` prefix, the app also accepts its `BLOB_STORE_ID` and `BLOB_READ_WRITE_TOKEN` variables.
2. Create a **private** Blob store for payment proofs. Connect it with the prefix `PRIVATE_BLOB`.
3. Connect both stores to the Production and Preview environments you deploy. Vercel's OIDC authentication is used automatically; do not put credentials in the repository or send them in chat.
4. Confirm the deployment environment contains `PUBLIC_BLOB_STORE_ID` and `PRIVATE_BLOB_STORE_ID`. If using read-write tokens instead of OIDC, the optional token variable names are `PUBLIC_BLOB_READ_WRITE_TOKEN` and `PRIVATE_BLOB_READ_WRITE_TOKEN`.
5. Redeploy after connecting the stores. Local development continues to use filesystem media when neither store ID is configured.

Public product and profile media use the public store's CDN URLs. Payment proofs use the private store and are delivered through an authenticated application route: customers can see only their own proof, while staff can review all proofs. Do not change the payment-proof store to public.

After deploying a code change, apply pending migrations from the repository root in PowerShell, with `DATABASE_URL` pointing to the same Neon database used by Vercel:

```powershell
.\.venv\Scripts\python.exe .\django_store\manage.py migrate
```

Then test product image upload, profile media, and payment proof access as both a customer and an administrator. Existing files in a local or previous Vercel deployment are not transferred automatically; upload them again after enabling Blob. Vercel Blob Hobby usage has monthly limits, so review the [Blob pricing and limits](https://vercel.com/docs/vercel-blob/usage-and-pricing) before using it for real customer data.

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
