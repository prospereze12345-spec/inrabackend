# INRA Studio Backend

This repository contains the Django REST API used by [INRA Studio](https://inrastudio.vercel.app). The frontend is maintained separately in [INRASTUDIO](https://github.com/prospereze12345-spec/INRASTUDIO).

The API handles user accounts, campaign jobs, generated files, pricing, usage limits and payments.

## Main parts

- `accounts`: registration, login and account-related endpoints.
- `ai_studio`: campaign creation, job status and generated results.
- `pricing`: plans, usage and payment-related services.

Campaign generation runs as an asynchronous job. The API creates the job, processes it through the configured services and makes the result available to the frontend. QStash is used for callback and retry-related work.

## Stack

- Python 3.12
- Django 5.2
- Django REST Framework
- Simple JWT
- PostgreSQL in deployed environments; SQLite can be used for local development
- Redis and QStash
- Cloudinary
- Gemini and Groq integrations

## Local setup

Create a virtual environment and install the requirements:

```bash
python -m venv .venv
```

On Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Set the environment variables for the services you need. The full application uses configuration for Django, the database, email, media storage, Redis, QStash, AI providers, payments and the frontend URL. Keep real credentials out of the repository.

Run the checks and start the server:

```bash
python manage.py check
python manage.py migrate
python manage.py runserver
```

The local API is available at http://127.0.0.1:8000/.

## Deployment notes

Set `DEBUG=False`, use a unique secret key and configure `ALLOWED_HOSTS` for the deployed domains. Add provider credentials through the hosting platform's environment settings, not in source code.

## Frontend

- [INRA Studio frontend](https://github.com/prospereze12345-spec/INRASTUDIO)
