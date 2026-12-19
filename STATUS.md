# Implementation status

## Implemented in this starter
- Discord bot startup and slash-command synchronization
- `/ping`, `/help`, `/commands`, `/owner`, `/rank`, `/staff`
- `/staffset` with basic rank checks
- `/vps` JSON inventory recording/listing (not provisioning)
- `/server` pending request recording/listing (not server creation)
- `/ticket` ticket record creation
- `/billing` billing inquiry record (does not process payments)
- `/audit` recent local audit events
- Basic permission checks and local JSON persistence

## Not implemented / not connected
- Full master-spec command registry and all listed commands
- PostgreSQL, Prisma, database migrations, or transactional persistence
- Next.js website and authentication pages
- Secure production rank/permission database and custom ranks
- Provider APIs, provider credential encryption, or real VPS provisioning
- Manual VPS reachability verification
- Minecraft server lifecycle management, nodes, plugin/mod/version installers
- Payment gateway, signed webhooks, invoices, subscriptions, refunds
- Email verification, password reset, web sessions, MFA
- TLS/domain automation, backup orchestration, monitoring, background queue
- Production rate limits, comprehensive validation, test suite, deployment health checks

## Release status
**Starter only — not production-ready, not connected, and not live.**
The JSON storage and basic authorization are suitable only for local prototyping. Do not expose this bot to sensitive operations or store credentials in its JSON files.
