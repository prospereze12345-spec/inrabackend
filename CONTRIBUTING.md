# Contributing

## Local setup

1. Use Python 3.12.
2. Create and activate a virtual environment.
3. Install dependencies with `pip install -r requirements.txt`.
4. Configure the environment variables required by the services under test.
5. Run `python manage.py check`, migrations and the relevant test suite.

## Engineering expectations

- Keep business logic out of large view functions; use focused services/selectors where appropriate.
- Enforce object ownership and permissions at the API boundary.
- Validate external webhook signatures and make callbacks idempotent.
- Treat provider timeouts, rate limits and malformed responses as expected failure modes.
- Never log access tokens, passwords, payment secrets or sensitive user data.
- Use database transactions for multi-step updates to balances, usage entitlements and payments.
- Keep migrations small and review generated SQL for risky changes.
- Add tests for authorization, failure paths, retries and concurrent requests.

## Pull request checklist

- [ ] API contract and permission behaviour are documented.
- [ ] Tests cover success, failure and authorization cases.
- [ ] Migrations are included and reviewed when models change.
- [ ] External integrations fail safely when unavailable.
- [ ] No credentials or user data are committed.
- [ ] Django system checks pass in a configured environment.
