# Security Policy

## Reporting

Do not publish exploitable details, credentials or personal data in public issues. Use GitHub private vulnerability reporting, if enabled, or contact the repository maintainer privately through GitHub.

Include affected endpoint, reproduction steps, impact and a safe proof of concept. Never attach production tokens or customer data.

## Security baseline

- Production must run with `DEBUG=False`, a strong secret key and explicit allowed hosts.
- Keep database, payment, AI, email, storage and webhook credentials in deployment secrets.
- Verify webhook signatures before processing callbacks.
- Make payment and asynchronous callbacks idempotent.
- Scope every campaign/job/media query to the authenticated owner unless explicitly public.
- Validate upload type, size and content; do not trust the client-provided MIME type.
- Apply rate limits to authentication, expensive generation and payment endpoints.
- Avoid returning internal exception details to API clients.
- Review Django deployment checks and dependency alerts before release.
