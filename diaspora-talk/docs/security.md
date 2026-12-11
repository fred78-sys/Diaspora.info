# Security baseline

Use separate secrets and databases for development, staging and production. Store production secrets only in hosting-provider secret managers. Restrict CORS to exact origins. Enforce authentication and role permissions server-side. Use secure, HttpOnly, SameSite cookies if cookie sessions are implemented, plus CSRF tokens for unsafe requests. Hash passwords with Argon2id or bcrypt using a maintained library. Redis-backed per-IP login throttling is implemented. Add upload scanning, broader request size limits, structured redacted logs, dependency scanning and backups.

Do not expose stack traces or internal exception details to clients. Do not fetch arbitrary user-provided URLs from the API; source collection adapters must enforce approved hosts, DNS/IP protections, redirects policy and egress controls to prevent SSRF.

## Login throttling

The API applies a Redis-backed per-client-IP attempt counter to sign-in requests. The default is 10 attempts per 15-minute window and is configurable with `LOGIN_RATE_LIMIT` and `LOGIN_RATE_WINDOW_SECONDS`. In production, sign-in fails closed with a temporary service error if Redis is unavailable. This does not replace MFA, account-level abuse detection, bot mitigation or monitoring. Ensure the deployment's trusted-proxy configuration supplies the correct client IP; do not blindly trust user-supplied forwarding headers.

Newsletter sign-up is also throttled by hashed client-IP and email identifiers through Redis. The default limits are 10 requests per IP and 3 requests per address per 24-hour window. The address is not considered subscribed until the one-time confirmation token is redeemed.
