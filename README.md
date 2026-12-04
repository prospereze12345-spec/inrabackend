# INRA Studio Backend

Django REST API for INRA Studio, an AI-assisted campaign-generation product for product sellers.

The backend manages accounts, campaign jobs, generated media, pricing, usage entitlements and payment-provider integrations. It is designed to work with the separate [Next.js frontend](https://github.com/prospereze12345-spec/INRASTUDIO).

## Main capabilities

- Account registration, login, verification and JWT-based API authentication.
- Campaign creation, status tracking and result retrieval.
- Asynchronous campaign processing with QStash-backed webhook/retry handling.
- Flyer, image and video asset storage using configured media providers.
- Caption and flyer data returned through campaign result endpoints.
- Pricing plans, usage entitlements and generation-usage tracking.
- Payment initiation, verification and provider webhook handling.
- Recent-campaign retrieval scoped to the authenticated user.

## Architecture

```text
Next.js frontend
      |
      | authenticated REST requests
      v
Django REST Framework
      |
      +--> accounts
      +--> ai_studio
      |      +--> campaign/job lifecycle
      |      +--> AI and media-processing services
      |      +--> QStash callbacks and retries
      |
      +--> pricing
             +--> plans and entitlements
             +--> usage tracking
             +--> payment-provider services

External integrations are configured through environment variables:
database, Redis, QStash, media storage, AI providers and payment providers.
```

## Technology

- Python 3.12
- Django 5.2
- Django REST Framework
- Simple JWT
- PostgreSQL through `dj-database-url` (SQLite is the local default in settings)
- Redis / django-redis
- QStash for asynchronous webhook delivery and retries
- Cloudinary storage
- Gemini and Groq integrations
- Docker and GitHub Actions for the video-rendering workflow

## Local development

Create and activate a virtual environment, then install dependencies:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

Configure the environment variables required by the services you intend to run. The settings module reads configuration for Django, the database, frontend/site URLs, Cloudinary, email, Redis, QStash, AI providers, payment providers and the video-render callback integration. Do not commit real credentials.

Then run:

```bash
python manage.py check
python manage.py migrate
python manage.py runserver
```

The API is served locally at http://127.0.0.1:8000/.

## Important configuration

Production deployments must explicitly set `DEBUG=False`, a strong unique `SECRET_KEY`, and the correct `ALLOWED_HOSTS`. Configure provider credentials as deployment secrets, not in source files. Review the production security settings before deploying a new environment.

## Related project

- [INRA Studio frontend](https://github.com/prospereze12345-spec/INRASTUDIO)
- [Live application](https://inrastudio.vercel.app)

## Testing

The repository's automated test coverage is not yet described here. Add tests for account verification, job ownership/isolation, retry/idempotency behaviour, payment webhooks, usage entitlement concurrency and campaign result access before treating these flows as fully covered.
