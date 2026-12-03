# Erands — Kenya-First Social Travel & Group-Savings Platform

> **Repository status:** architecture and implementation scaffold. The repository contains the agreed monorepo layout, starter configuration and selected feature specifications. It is **not yet a complete, production-ready application**.

Erands is a mobile-first social travel and group-savings platform designed to help people discover, organize and participate in shared experiences across Kenya and, later, East Africa. Example activities include road trips, hikes, game parks, museums and other group outings.

The product combines three ideas:

1. **Trust and accountability** — phone authentication, tiered identity verification and participant history.
2. **Organized group travel** — host-created Erands, discovery, join requests, capacity management and trip budgeting.
3. **Transparent group contributions** — payment tracking, a financial ledger and governed payout requests, subject to a legally and operationally suitable provider arrangement.

The product also includes a social layer: a public Q&A lobby for each Erand and a private crew chat for confirmed participants.

---

## Contents

- [Product scope](#product-scope)
- [MVP and Phase 2](#mvp-and-phase-2)
- [Technology stack](#technology-stack)
- [Architecture principles](#architecture-principles)
- [Repository structure](#repository-structure)
- [Feature ownership](#feature-ownership)
- [Shared infrastructure](#shared-infrastructure)
- [Getting started](#getting-started)
- [Environment configuration](#environment-configuration)
- [Development workflow](#development-workflow)
- [Testing and quality](#testing-and-quality)
- [Database and migrations](#database-and-migrations)
- [Security and privacy](#security-and-privacy)
- [Documentation](#documentation)
- [Contribution guidelines](#contribution-guidelines)
- [Current status and implementation caveats](#current-status-and-implementation-caveats)
- [Product decisions still requiring confirmation](#product-decisions-still-requiring-confirmation)

## Product scope

### Primary user roles

| Role | Description | Typical capabilities |
|---|---|---|
| Explorer | A person looking for group experiences | Discover public Erands, view details, ask public questions, apply to join, contribute after approval |
| Host | A person organizing an Erand | Create and manage Erands, review join requests where enabled, manage participants and initiate governed payout requests |
| Administrator | An authorized platform operator | Moderate users/listings, review reports, investigate operational issues and access administrative reporting |

A user account may act as an Explorer and, when eligible, a Host. Role and verification checks are enforced by the backend. A frontend badge or hidden/visible button is never an authorization control.

### Product concepts

- **Erand:** A hosted group outing with a destination, dates, capacity, photos, budget and participation rules.
- **Vibe Card:** A public-safe representation of a person's profile, travel interests and approved verification indicators.
- **Tier 1:** Phone-verified account status. The original product specification associates it with browsing, public-lobby participation and applying to join open trips.
- **Tier 2:** Identity-verified status based on an approved identity-document and selfie/liveness verification workflow. The original product specification requires Tier 2 for hosting and approving Money Bank payouts.
- **Money Bank:** The product's group-contribution and payout-governance concept. Its actual custody/disbursement model must pass legal and provider clearance before funds are held or released under an Erands-controlled arrangement.
- **Crew Chat:** The private group conversation associated with an Erand, unlocked according to the confirmed-participant policy.

## MVP and Phase 2

The table below reflects the current working scope assembled from the original Erands PRD and the later project decisions. The individual feature specifications and owner decisions remain the detailed source for implementation.

| Capability | Current priority | Notes |
|---|---|---|
| Registration and authentication | MVP | Phone OTP primary; Google OAuth alternative; shared session handling |
| User profiles and Vibe Cards | MVP | Public-safe profile fields and travel interests; reliability score deferred |
| Phone and identity verification | MVP | Tier 1 phone status plus Tier 2 ID/passport and selfie/liveness; provider is not preselected |
| Erand creation and discovery | MVP | Draft/publish lifecycle, public listings, feed/search/filtering |
| Join requests and participant management | MVP | Host review, capacity-safe slot allocation, membership states and waitlist mechanics |
| Budget calculator | MVP | Itemized costs and per-person contribution/payment requirement; calculation policy needs owner sign-off |
| Payment integration and contribution tracking | MVP | M-Pesa-oriented provider integration and confirmed contribution tracking |
| Financial ledger | MVP | Auditable double-entry records; no manual balance-only accounting |
| Withdrawal requests and voting interface | MVP | Request/approval governance UI and server-side rules |
| Actual automated fund custody and disbursement | Conditional | Only after legal, licensing, safeguarding and provider clearance |
| Public Erand Lobby and Crew Chat | MVP | Public Q&A and confirmed-participant chat access |
| Admin dashboard and reporting | MVP | User/listing moderation, reports, audit visibility and operational views |
| Photo uploads | MVP | Up to five photos per Erand per original PRD |
| Video previews | Phase 2 | Original PRD proposed two clips up to 30 seconds; deferred from current MVP scope |
| One-to-one messaging / Vibe Requests | Phase 2 | Public Lobby and Crew Chat are the current MVP social scope |
| Automated reliability score | Phase 2 | Requires trusted attendance and cancellation outcomes |
| Erands Pro subscriptions | Phase 2 | Pricing, billing and entitlements require owner/provider decisions |
| Advanced participant qualification | Phase 2 | Custom filters, age-bracket rules and premium qualification controls |
| Automated referral wallets | Phase 2 | Manual promo codes may be used at launch if approved |

## Technology stack

### Approved application stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React + TypeScript + Vite | Responsive user interface and feature modules |
| Backend | Python + FastAPI | Versioned REST API and modular business logic |
| Database | PostgreSQL | Durable relational source of truth |
| ORM | SQLAlchemy | Backend data access and transaction management |
| Schema validation | Pydantic | API request/response validation |
| Migrations | Alembic | One centrally managed database migration history |
| Connection pooling | PgBouncer, transaction pooling | Reuse and control PostgreSQL server connections |
| Cache / shared rate-limit state | Redis | Cache, short-lived workflow state and distributed rate-limit counters |
| Background processing | Celery | Asynchronous jobs, provider callbacks/retries and scheduled work |

### Supporting integrations (provider not yet finalized)

| Capability | Candidate approach | Selection rule |
|---|---|---|
| SMS OTP | SMS provider adapter | Developers select a provider after delivery, reliability, coverage and cost tests |
| Google sign-in | Google OAuth / OpenID Connect | Use authorization code flow with PKCE and strict token validation |
| Identity verification | Smile ID, Dojah or suitable alternative | Provider selection is an implementation-time developer decision after proof-of-concept and compliance checks |
| Payments / M-Pesa | Approved payment provider with Kenya support | Confirm collection, refunds, settlement, disbursement, safeguarding and the intended funds-flow model |
| Media | Cloudinary or S3-compatible storage + CDN | Use a shared media adapter; validate image handling, access controls and costs |
| Chat | Managed chat provider or approved equivalent | Use a provider adapter; enforce Erand membership permissions server-side |
| Push notifications | FCM / web-push-capable service or equivalent | Choose based on the final client platform and supported channels |

No candidate provider listed above is a final procurement or legal approval.

## Architecture principles

### 1. Modular monolith first

The MVP uses one FastAPI application organized into bounded feature modules. Modules should be independently understandable and testable, but they are **not separate microservices** and must not create their own duplicated infrastructure.

### 2. One owner per business capability

Each feature owns its business rules, write operations and domain tables. Other features consume its service/API/event contracts or read projections. A feature must not directly mutate another feature's tables.

### 3. Shared infrastructure is implemented once

The following are platform capabilities, not feature-specific copies:

- SQLAlchemy database session and transaction configuration
- PgBouncer connection-pooling integration
- Redis connection/client configuration
- API rate-limiting middleware/service
- Celery application, queues and worker deployment
- Shared transactional outbox/event-delivery mechanism
- Common authentication context, authorization primitives, logging and observability
- External-provider adapter conventions

Feature modules use these shared capabilities through stable interfaces.

### 4. React never connects directly to PostgreSQL

The browser calls FastAPI over HTTPS. All authorization, validation and business decisions happen in the backend.

### 5. PostgreSQL is the source of truth

Redis may accelerate reads or hold temporary state, but it is not the final authority for account status, identity verification, participant capacity, payment settlement or ledger balances. Critical invariants are enforced transactionally in PostgreSQL.

### 6. One central migration history

SQLAlchemy models live with the backend module that owns them. Alembic revisions are centrally maintained under `database/migrations/`.

### 7. Provider integrations are replaceable

SMS, KYC, payments, media and chat integrations sit behind adapters. Business logic should not depend directly on provider-specific response formats.

### 8. Financial and identity-sensitive operations fail safely

Never treat a browser redirect as proof of payment, a self-declared field as KYC, or a cached slot count as a reservation. Provider callbacks must be authenticated, validated, deduplicated and processed idempotently.

## Repository structure

```text
erands/
├── .github/                         # CI workflows and contribution templates
├── frontend/                        # React + TypeScript application
│   └── src/
│       ├── app/                     # App bootstrap, routes and providers
│       ├── components/              # Shared UI components
│       ├── features/                # Feature-specific UI modules
│       ├── hooks/                   # Shared React hooks
│       ├── lib/                     # API client, query client and utilities
│       ├── styles/                  # Global styles and theme
│       └── types/                   # Shared frontend types
├── backend/                         # FastAPI modular monolith
│   └── app/
│       ├── api/v1/                  # API version router
│       ├── core/                    # Settings, security, logging
│       ├── modules/                 # Feature-owned routes/services/models
│       ├── shared/                  # Shared DB, Redis, rate limit, Celery, outbox
│       ├── integrations/             # External provider adapters
│       └── workers/                 # Celery task registration
├── database/                        # Central Alembic history, seed and SQL tools
├── infra/                           # Local/deployment configuration
│   ├── docker/
│   ├── pgbouncer/
│   ├── redis/
│   └── monitoring/
├── docs/                            # SRS, architecture, API and feature specs
│   ├── architecture/
│   ├── api/
│   ├── features/specifications/
│   └── runbooks/
├── tests/                           # Cross-module and end-to-end tests
├── scripts/                         # Developer/maintenance scripts
├── .env.example
├── docker-compose.yml
└── README.md
```

See [`docs/architecture/github-repository-layout.md`](docs/architecture/github-repository-layout.md) for the fuller scaffold map.

## Feature ownership

| Feature | Frontend directory | Backend directory | Owns |
|---|---|---|---|
| 01 Registration & Authentication | `frontend/src/features/auth/` | `backend/app/modules/auth/` | Account identities, phone OTP flow, Google identity linking, sessions and authentication policy |
| 02 Profiles & Vibe Cards | `frontend/src/features/profiles/` | `backend/app/modules/profiles/` | Profile details, travel interests, visibility and public-safe Vibe Card projection |
| 03 Phone & Identity Verification | `frontend/src/features/verification/` | `backend/app/modules/verification/` | Verification cases, provider adapter results and authoritative verification status |
| 04 Erand Creation & Discovery | `frontend/src/features/erands/` | `backend/app/modules/erands/` | Erand records, categories, media associations, publishing lifecycle and discovery queries |
| 05 Join Requests & Participants | `frontend/src/features/participants/` | `backend/app/modules/participants/` | Memberships, host decisions, capacity occupancy, holds and waitlist |
| 06 Budget Calculator | `frontend/src/features/budget/` | `backend/app/modules/budgets/` | Itemized trip budget, versions, per-person amount and payment schedule requirements |
| 07 Payments & Contributions | `frontend/src/features/payments/` | `backend/app/modules/payments/` | Payment intents, attempts, provider callbacks, settlements and contribution status |
| 08 Financial Ledger | `frontend/src/features/ledger/` | `backend/app/modules/ledger/` | Ledger accounts, immutable double-entry entries and reconciliation |
| 09 Withdrawal Requests & Voting | `frontend/src/features/payouts/` | `backend/app/modules/payouts/` | Payout requests, vote records, quorum/governance state and authorization |
| 10 Custody / Disbursement | Provider and financial integration surfaces | Provider boundary coordinated with payments/payouts | Actual custody and disbursement only after legal/provider clearance; not assumed to be an Erands-owned wallet |
| 11 Public Lobby & Crew Chat | `frontend/src/features/messaging/` | `backend/app/modules/messaging/` | Erand public Q&A and private crew-chat permissions/integration |
| 12 Admin Dashboard & Reporting | `frontend/src/features/admin/` | `backend/app/modules/admin/` | Administrative workflows, reports and moderation tools |
| 13 Photo Media | Erand/media UI | Shared media integration + Feature 04 association | Feature 04 owns ordered Erand-photo associations; shared media integration owns media bytes and delivery |

A feature's detailed specification defines its exact write ownership, API contracts and events. The map above is a boundary summary, not a claim that all modules are already implemented.

## Shared infrastructure

### PgBouncer transaction pooling

FastAPI/SQLAlchemy connects to PostgreSQL through PgBouncer for application runtime traffic. Transaction pooling is the approved mode. Database transactions must be short. Do not rely on session-level state surviving from one transaction to another. Migration and administration traffic may use a separately controlled direct PostgreSQL connection when required.

### Redis caching and API rate limiting

Use the shared Redis deployment/client. Cache keys must be namespaced by feature and invalidated through domain events or a defined TTL. Rate-limit counters must be shared across FastAPI instances. Redis is not the durable source of truth for critical state.

### Celery background processing

Use the shared Celery application and worker deployment for asynchronous tasks such as SMS delivery, media processing, notifications, provider retries, expiry jobs and outbox delivery. Add feature-specific task functions, not feature-specific Celery infrastructure.

### Transactional outbox

Where a database change must reliably publish an event, write the domain change and outbox event in the same PostgreSQL transaction. Shared workers deliver the event at least once; consumers must deduplicate and process idempotently.

## Getting started

### Prerequisites

Recommended developer tooling:

- Git
- Node.js 20 LTS or a compatible current LTS release
- npm
- Python 3.11 or newer
- Docker Engine and Docker Compose plugin (for local infrastructure once configuration is completed)
- A code editor such as VS Code

Versions should be standardized in CI and pinned in the implementation setup guide before the team begins feature implementation.

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd erands
```

### 2. Configure local environment variables

Linux/macOS:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace local placeholders. Never commit `.env` or real credentials. The current root `.env.example` is intentionally minimal; feature-specific settings must be added as each integration is implemented.

### 3. Start the frontend scaffold

```bash
cd frontend
npm install
npm run dev
```

Vite prints the local development URL in the terminal. The current frontend is a scaffold/placeholder until feature screens are implemented.

### 4. Start the backend scaffold

Open a second terminal:

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:

```bash
# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Linux/macOS
source .venv/bin/activate
```

Install the project and development dependencies:

```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The current backend scaffold exposes `GET /health`. Feature routers and database-backed services are added as implementation proceeds.

### 5. Local infrastructure

The current `docker-compose.yml` is an **illustrative starting configuration**, not a ready-to-use full local stack. Before relying on it, the infrastructure owner must complete and validate:

- PostgreSQL and PgBouncer credentials/authentication file handling
- Local-only port mappings (where needed)
- Container health checks and dependency readiness
- Persistent volumes and backup policy
- Redis authentication/network policy
- Application and worker build/run definitions
- Development-safe secrets and configuration loading

Do not deploy the sample Compose configuration to production. After it is completed, the approved local startup command and service health checks should be documented here.

## Environment configuration

Never commit actual passwords, signing keys, OAuth secrets, payment credentials, SMS keys or KYC credentials.

| Variable | Purpose | Example / note |
|---|---|---|
| `APP_ENV` | Runtime environment | `development`, `test`, `production` |
| `POSTGRES_DB` | Database name | `erands_dev` |
| `POSTGRES_USER` | Database application user | Local-only value |
| `POSTGRES_PASSWORD` | Database password | Generate a unique local secret |
| `POSTGRES_HOST` | Runtime DB host | `pgbouncer` inside the compose network |
| `POSTGRES_PORT` | Runtime DB port | `6432` for PgBouncer transaction pool |
| `REDIS_URL` | Shared Redis connection | Use the correct database/credentials per environment |
| `DATABASE_URL` | Optional full SQLAlchemy URL | Keep secrets out of source control |
| `JWT_SIGNING_KEY` | Access-token signing material | Use secret management in deployed environments |
| `GOOGLE_CLIENT_ID` | Google OAuth client identifier | Configure registered redirect URIs |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret | Secret manager only outside local development |
| `SMS_PROVIDER_*` | SMS adapter configuration | Provider selected during implementation |
| `KYC_PROVIDER_*` | KYC adapter configuration | Provider selected after proof-of-concept |
| `PAYMENT_PROVIDER_*` | Payment adapter configuration | Provider selected after legal/commercial review |
| `MEDIA_PROVIDER_*` | Media adapter configuration | Cloudinary/S3 or alternative |

The exact variable names and settings schema must be finalized in `backend/app/core/config.py` as integrations are implemented.

## Development workflow

1. Create a feature branch from the agreed base branch.
2. Read the corresponding feature specification before changing that feature.
3. Keep UI work in the matching React `features/` folder.
4. Keep business rules, schemas, repositories and domain models in the matching FastAPI module.
5. Use the owning module's service contract instead of directly querying or mutating another module's tables.
6. Add Alembic migrations centrally under `database/migrations/` when schema changes are required.
7. Add or update unit, integration and end-to-end tests.
8. Run formatting, linting, type checks and tests relevant to the change.
9. Open a pull request with scope, test evidence, migration notes and screenshots where useful.

### Suggested branch naming

```text
feature/feature-04-erand-discovery
fix/feature-05-slot-expiry
chore/update-api-contracts
docs/update-srs
```

### Commit message examples

```text
feat(erands): add draft creation endpoint
fix(participants): prevent duplicate active memberships
docs(srs): clarify payment custody gate
```

## Testing and quality

The repository is expected to use:

| Layer | Tool / approach | Main purpose |
|---|---|---|
| Frontend unit/component | Vitest and React Testing Library (to be added/configured) | Components, hooks and client-side state |
| Frontend end-to-end | Playwright (to be added/configured) | Real user journeys across routes |
| Backend unit | Pytest | Domain rules and services |
| Backend API/integration | Pytest + HTTPX | API contracts, database and provider adapters |
| Database | Migration tests and PostgreSQL integration tests | Constraints, transactions and data integrity |
| Concurrency | Parallel integration tests | Capacity/slot allocation, idempotency and ledger integrity |
| Security | Dependency scanning, secret scanning and targeted tests | Auth, authorization, webhook validation and sensitive data |

Critical invariants include:

- An Erand's `confirmed_count + held_count` must never exceed its capacity limit.
- A participant cannot become confirmed through a frontend action; only an authoritative Feature 07 settlement event or a documented approved exception can do so.
- A payment provider event must not be applied more than once.
- Ledger entries are immutable and balanced; corrections use compensating entries.
- Verification status is authoritative only in Feature 03.
- No feature may silently bypass shared rate limiting or authorization checks.

## Database and migrations

- PostgreSQL is the durable source of truth.
- SQLAlchemy models are defined in the backend feature module that owns the data.
- Alembic migration files live in one central history under `database/migrations/versions/`.
- Review generated migrations manually; do not blindly accept auto-generated output.
- Use UUID primary keys where the feature specifications require them.
- Store timestamps in UTC using timezone-aware database types; retain the relevant IANA timezone for user-facing trip times.
- Add database constraints for invariants that must survive concurrent requests.
- Runtime traffic should use PgBouncer transaction pooling. Migration/admin jobs may use a separate controlled connection path where appropriate.

## Security and privacy

- Use HTTPS in deployed environments.
- Enforce authentication, authorization and account-state checks on the backend.
- Protect OTP, OAuth, payment and KYC flows against replay, enumeration, brute force and forged callbacks.
- Store secrets in environment/secret-management systems, never in Git.
- Collect only profile, identity and location information needed for a defined purpose.
- Do not expose identity-document images, biometric data, private phone numbers, private addresses or internal media keys in public API responses.
- Define retention, deletion, access and incident-response procedures before production launch.
- Complete applicable Kenya data-protection and biometric-data compliance work before processing live identity/biometric data.
- Obtain legal/provider clearance before Erands takes custody of, controls or describes itself as holding user funds in escrow.

## Documentation

| Document | Location | Purpose |
|---|---|---|
| Project README | [`README.md`](README.md) | Product and developer entry point |
| Software Requirements Specification (GitHub Markdown) | [`docs/SRS.md`](docs/SRS.md) | Canonical project-level requirements, architecture boundaries, NFRs and acceptance criteria |
| SRS (editable Word) | [`docs/Erands_Software_Requirements_Specification_v1.0.docx`](docs/Erands_Software_Requirements_Specification_v1.0.docx) | Editable review/approval copy |
| SRS (PDF) | [`docs/Erands_Software_Requirements_Specification_v1.0.pdf`](docs/Erands_Software_Requirements_Specification_v1.0.pdf) | Fixed-layout reading copy |
| Repository layout | [`docs/architecture/github-repository-layout.md`](docs/architecture/github-repository-layout.md) | GitHub folder/file responsibilities |
| System architecture | [`docs/architecture/erands-system-architecture.png`](docs/architecture/erands-system-architecture.png) | High-level architecture diagram |
| Feature specifications 01–05 | [`docs/features/specifications/`](docs/features/specifications/) | Detailed feature-level design and API/data contracts |
| Feature index | [`docs/features/README.md`](docs/features/README.md) | Feature specification register |
| API documentation | [`docs/api/`](docs/api/) | OpenAPI/API conventions as implementation proceeds |
| Runbooks | [`docs/runbooks/`](docs/runbooks/) | Operations, deployment and incident procedures |

FastAPI's OpenAPI/Swagger interface will be available from the running backend once routers are implemented and exposed by the application.

## Contribution guidelines

Before submitting a pull request:

- Explain the user/business outcome and affected feature.
- Identify any cross-feature contract changes.
- Include migration and rollback considerations.
- Add tests for success, invalid input, authorization failure and dependency failure.
- Include evidence for concurrency-sensitive operations.
- Update the SRS, feature spec, API docs or runbook when behaviour or contracts change.
- Never include real secrets, personal data, identity documents or production payment data in commits or tests.

## Current status and implementation caveats

The repository currently represents the agreed architecture and a development scaffold. Specifically:

- The React entry point is a placeholder.
- The FastAPI application currently exposes a health endpoint; feature routers/services are planned modules.
- Backend module folders and test folders are structural starting points, not completed business features.
- The Docker Compose definition is illustrative and needs local authentication, networking, health-check and worker configuration before it can be treated as a working full-stack environment.
- Feature specifications 01–05 are documented; implementation status must be tracked separately from documentation status.
- Features 06 onward remain to be specified in sequence.

Do not represent a documented feature as implemented until its code, tests, integration and acceptance criteria have passed review.

## Product decisions still requiring confirmation

The following decisions are intentionally not hard-coded as final requirements:

1. Final SMS, KYC, payment, media, chat and push-notification providers.
2. The legal and operational model for custody, safeguarding, refunds and disbursement of pooled funds.
3. Budget allocation formula, headcount denominator, treatment of contingency/fees and installment cutoffs.
4. Whether host review is available to every MVP host or restricted by a future subscription entitlement.
5. Waitlist enablement, offer duration, payment-hold limits and late-settlement policy.
6. Cancellation, host-removal, refund, dispute and appeal policies.
7. Voting denominator, quorum, approval threshold, payout-beneficiary exclusions and expiry rules.
8. User age/minimum-age policy and which age information, if any, can appear in a public Vibe Card.
9. First-release client target: responsive web/PWA versus native Android/iOS applications.
10. Production performance SLOs, uptime target, backup RPO/RTO and retention schedules.

Until an owner decision is recorded, these items must remain configurable or gated and must not be invented independently by developers.

---

**Project principle:** Every feature must be independently understandable, but must reuse the shared platform and must not introduce duplicate implementations of infrastructure already approved for Erands.
