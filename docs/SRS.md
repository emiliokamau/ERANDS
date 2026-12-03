---
title: "Erands — Software Requirements Specification"
subtitle: "Project-Level SRS | Kenya-First Social Travel and Group-Savings Platform"
author: "Erands Product & Engineering"
date: "04 December 2026"
version: "1.0"
status: "Consolidated working baseline — owner review required"
---

# Document control

| Item | Value |
|---|---|
| Product | Erands |
| Document | Software Requirements Specification (SRS) |
| Version | 1.0 — consolidated working baseline |
| Date | 04 December 2026 |
| Market | Kenya-first launch; East Africa expansion is a future direction |
| Frontend | React + TypeScript |
| Backend | Python + FastAPI |
| Primary database | PostgreSQL |
| Architecture | Modular monolith in a GitHub monorepo |
| Status | Consolidated from product brief and Feature 01–05 specifications; owner decisions remain open |
| Primary audience | Product owner, project manager, frontend/backend developers, database engineer, QA, security/privacy reviewers and operations |

> **Status interpretation:** This SRS consolidates requirements and approved technical direction. It is not evidence that the application has been implemented or that third-party providers, financial arrangements or all commercial policies have been approved. Requirements marked **TBD**, **proposed** or **conditional** require an explicit owner decision before release.

# Contents

- [1. Introduction](#1-introduction)
- [2. Overall description](#2-overall-description)
- [3. System architecture and boundaries](#3-system-architecture-and-boundaries)
- [4. Functional requirements](#4-functional-requirements)
- [5. External interface requirements](#5-external-interface-requirements)
- [6. Data requirements and ownership](#6-data-requirements-and-ownership)
- [7. Business rules and state invariants](#7-business-rules-and-state-invariants)
- [8. Non-functional requirements](#8-non-functional-requirements)
- [9. API and integration conventions](#9-api-and-integration-conventions)
- [10. Verification and acceptance strategy](#10-verification-and-acceptance-strategy)
- [11. Release scope and prioritization](#11-release-scope-and-prioritization)
- [12. Open decisions and risk register](#12-open-decisions-and-risk-register)
- [13. Traceability matrix](#13-traceability-matrix)
- [14. Change control and maintenance](#14-change-control-and-maintenance)

# 1. Introduction

## 1.1 Purpose

This Software Requirements Specification defines the project-level functional requirements, external interfaces, data responsibilities, architecture constraints, non-functional requirements, acceptance conditions and unresolved decisions for Erands.

It provides a common baseline for estimating, designing, implementing, testing and accepting the product. Detailed feature documents define implementation-level workflows, schemas and API contracts for individual modules. This SRS defines how those modules fit together and which module owns each business capability.

## 1.2 Product scope

Erands is a mobile-first social travel and group-savings platform for people organizing and joining group outings such as road trips, hikes, game parks, museums and similar experiences.

The product aims to reduce two problems identified in the original product brief:

- **Trip flaking:** People commit to group trips and later fail to follow through, creating uncertainty for hosts and other participants.
- **Stranger trust:** Participants need a reliable way to understand who is hosting and who else may attend before committing to a trip.

Erands addresses these problems through:

1. Phone authentication and tiered identity verification.
2. User profiles and public Vibe Cards.
3. Erand creation, discovery and participant capacity management.
4. Budget planning, contributions and an auditable financial record.
5. Withdrawal request governance and participant voting, subject to the legal/provider arrangements for actual fund custody and disbursement.
6. Public trip Q&A and private crew communication.
7. Administrative moderation, reporting and platform operations.

## 1.3 Intended audience

| Audience | Expected use of this SRS |
|---|---|
| Product owner | Confirm product behaviour, priorities, business policies and release gates |
| Project manager | Scope, dependencies, sequencing, estimation and acceptance planning |
| Frontend developers | React application journeys, screens, API interactions and user states |
| Backend developers | FastAPI modules, business rules, data ownership, events and integrations |
| Database engineer | PostgreSQL schema, constraints, indexes, transactions and migrations |
| QA engineers | Functional, integration, security, performance and recovery test coverage |
| Security/privacy reviewer | Authentication, personal-data handling, identity/biometric processing and financial controls |
| Operations team | Deployment, monitoring, backups, incident handling and provider dependencies |

## 1.4 Conventions

- **Shall** indicates a mandatory requirement for the stated release scope.
- **Should** indicates a recommended design choice that may be changed through a documented decision.
- **May** indicates an optional capability.
- **MVP** means the current minimum viable release scope.
- **Phase 2** means explicitly deferred functionality.
- **Conditional** means implementation or production activation depends on a legal, provider, security or business gate.
- Requirements use identifiers such as `FR-AUTH-001` and `NFR-SEC-001` to support traceability and test evidence.
- A detailed feature specification may add implementation details but must not contradict the ownership and security boundaries in this SRS without an approved change.

## 1.5 Source documents and precedence

The SRS is based on:

1. *Project Erands — Product Requirements & Technical Specification (v1.0)*, six-page product brief supplied by the project owner.
2. *Feature 01 — Registration and Authentication*, detailed feature specification.
3. *Feature 02 — User Profiles and Vibe Cards*, detailed feature specification.
4. *Feature 03 — Phone and Identity Verification*, detailed feature specification.
5. *Feature 04 — Erand Creation and Discovery*, detailed feature specification.
6. *Feature 05 — Join Requests and Participant Management*, detailed feature specification.
7. Subsequent project decisions establishing React + FastAPI, the monorepo, PgBouncer transaction pooling, API rate limiting, Redis caching and shared background processing.
8. The current MVP/Phase 2 prioritization supplied during project refinement.

Where later owner-approved scope decisions differ from the original PRD, the later approved scope controls. If an item is not explicitly approved, it remains a proposed requirement or an open decision.

## 1.6 Definitions and abbreviations

| Term | Meaning |
|---|---|
| Erand | A hosted group outing/listing with destination, dates, capacity, media, budget and participation settings |
| Explorer | A user discovering and applying to join an Erand |
| Host | A user organizing an Erand; Tier 2 verification is required by the original product specification |
| Vibe Card | Public-safe user profile view containing selected profile and travel-interest information |
| Tier 1 | Phone-verified account status used for basic platform access |
| Tier 2 | National ID/passport plus selfie/liveness identity verification status |
| Money Bank | Erands' group contribution and payout-governance concept; not a statement that Erands itself is a licensed custodian |
| OTP | One-time password/code sent to a phone number |
| KYC | Know Your Customer / identity verification process |
| PSP | Payment Service Provider |
| STK Push | M-Pesa payment initiation flow that prompts a payer to authorize payment on their device |
| PWA | Progressive Web Application |
| RBAC | Role-Based Access Control |
| ORM | Object-Relational Mapper |
| Outbox | Transactional record used to deliver domain events reliably after a database commit |
| FIFO | First In, First Out ordering |
| SLO | Service Level Objective |
| RPO / RTO | Recovery Point Objective / Recovery Time Objective |

# 2. Overall description

## 2.1 Product perspective

Erands is a browser/mobile-first application backed by a centralized FastAPI modular monolith. The React client communicates with the backend through HTTPS REST APIs. PostgreSQL stores durable business records. PgBouncer pools application database connections using transaction pooling. Redis provides shared caching, rate-limit state and short-lived workflow state. Celery runs asynchronous tasks using one shared worker deployment.

External services may provide SMS, Google identity, KYC, payment, media storage/CDN, messaging and push notification capabilities. The selected providers are not fixed by this SRS; provider adapters are required so business logic is not tied to a single vendor.

## 2.2 Product functions

At a high level, Erands shall provide:

- account registration, sign-in, session handling and authorization;
- user profile creation, editing and public Vibe Cards;
- phone and identity verification with provider-independent workflow contracts;
- Erand draft creation, editing, publishing, cancellation and discovery;
- photo upload and listing-media management;
- join requests, host review, participant records, slot holds and waitlist;
- itemized budget planning and contribution requirements;
- M-Pesa-oriented payment initiation, provider callback processing and contribution tracking;
- double-entry financial ledger and reconciliation;
- withdrawal requests and participant voting;
- legally/provider-cleared custody and disbursement where enabled;
- Public Lobby and Crew Chat;
- notifications and an administrative dashboard/reporting tools.

## 2.3 User classes and characteristics

### Explorer

An Explorer is an authenticated user who browses the public feed, reads Erand details, asks questions in public lobbies and applies to join. Tier 1 phone verification is required for browse/join access under the original product rules.

### Host

A Host creates and manages Erands. The original PRD requires Tier 2 identity verification before hosting. A Host can configure capacity, dates, destination and budget, manage incoming requests and view participant states. The scope of host-review controls and premium restrictions requires owner confirmation.

### Administrator / moderator

An Administrator uses a restricted interface for moderation, user/report review, listing actions and operational reporting. Admin permissions must be separated from ordinary user roles, audited and protected by stronger access controls.

### Support / operations user

A limited operational role may be used to investigate provider failures, reconcile callbacks or review user support cases. It must not have unrestricted access to identity documents, biometrics or payment secrets. Exact role definitions are TBD.

## 2.4 Operating environment

- Frontend: React + TypeScript application built with Vite in the current scaffold.
- Initial client delivery: responsive web/PWA is the recommended first implementation interpretation. Whether native Android/iOS applications are mandatory is TBD.
- Backend: Python 3.11+ and FastAPI.
- Database: PostgreSQL; PostGIS may be used for nearby discovery queries.
- ORM/migrations: SQLAlchemy and Alembic.
- Connection management: PgBouncer in transaction-pooling mode.
- Cache and distributed rate-limit state: Redis.
- Background processing: Celery.
- Deployment: containerized services are anticipated; final cloud/hosting provider is TBD.

## 2.5 Design and implementation constraints

1. The backend shall remain a modular monolith for the MVP; no feature may introduce an independent infrastructure stack without an approved architecture decision.
2. All browser data access shall pass through FastAPI; React shall never connect directly to PostgreSQL or Redis.
3. PostgreSQL is the durable source of truth for account status, verification status, membership occupancy, payment records and ledger entries.
4. PgBouncer transaction pooling is an approved design decision. Code shall not depend on session-level PostgreSQL state persisting across separate transactions.
5. Redis is not the final authority for critical business invariants such as slot allocation, payment settlement or ledger balance.
6. Background tasks shall use the shared Celery application/workers and a reliable outbox pattern where database updates must produce events.
7. External providers shall be integrated through replaceable adapters.
8. One central Alembic migration history shall be maintained under `database/migrations/`.
9. Critical state transitions must be idempotent and safe under duplicate requests, webhook retries and concurrent operations.
10. Features must respect domain ownership and may not directly update another feature's tables.

## 2.6 Assumptions and dependencies

- Users can receive SMS on supported phone numbers; provider coverage and delivery costs must be validated.
- Google OAuth is available as an alternative identity provider, but it does not satisfy Tier 1 phone verification by itself.
- KYC provider options will be assessed by developers during implementation. Smile ID and Dojah are candidates, not final selections.
- A suitable provider/legal structure must be confirmed for collection, holding, refunding and disbursing group contributions.
- The product owner will approve budget rules, cancellation/refund policies, waitlist duration and voting rules before those are hard-coded.
- Messaging and notification providers remain implementation-time decisions.
- Hosting/deployment, backup and incident-response arrangements are not yet fixed.

# 3. System architecture and boundaries

## 3.1 Logical system architecture

![Erands logical system architecture](architecture/erands-system-architecture.png)

The architecture separates user interaction, feature logic, shared infrastructure, durable persistence and external provider integrations. Feature modules are logical boundaries inside one FastAPI application, not separate deployments in the MVP.

## 3.2 Shared infrastructure requirements

| Shared capability | Approved technology/pattern | Responsibility | Must not be duplicated by |
|---|---|---|---|
| Database access | SQLAlchemy shared session/transaction configuration | Connection lifecycle and transaction handling | Individual feature-specific database clients |
| Connection pooling | PgBouncer transaction pooling | Reuse/control PostgreSQL server connections | Feature-specific poolers |
| Cache and temporary state | Redis shared client/namespace policy | Cache, OTP/workflow temporary state, rate-limit counters | Separate Redis instances for each feature |
| API rate limiting | Shared FastAPI/Redis middleware/service | Protect API and sensitive flows across app instances | Per-feature ad hoc counters |
| Background processing | Shared Celery app/workers | Asynchronous tasks, retries and scheduled work | Independent Celery deployments per feature |
| Event delivery | Shared transactional outbox | Reliable domain-event publication and retries | Feature-specific brokers/outbox services |
| Authentication context | Feature 01 service/dependency | Resolve user/session/account state | Duplicate auth implementations |
| Notifications | Shared notification capability / Feature 11 boundary | Deliver authorized notifications | Direct provider calls from arbitrary modules |
| Logging/metrics | Shared observability conventions | Structured logs, metrics and tracing | Uncoordinated logging formats |

## 3.3 Feature ownership boundaries

| Feature | Domain ownership | Key consumers/dependencies |
|---|---|---|
| 01 Registration & Authentication | User account identities, phone OTP authentication, Google identity linking, sessions and authentication context | All authenticated features |
| 02 Profiles & Vibe Cards | Profile fields, travel interests, visibility and public-safe Vibe Card projection | Discovery, host review, participant lists, social layer |
| 03 Phone & Identity Verification | Verification cases, provider outcomes and authoritative Tier 1/Tier 2 verification status | Host authorization, payout authorization, public verification badges |
| 04 Erand Creation & Discovery | Erand core records, category reference data, listing-media associations, publication lifecycle and discovery query rules | Feature 05, 06, 02, 03 and frontend discovery |
| 05 Join Requests & Participants | Membership requests, membership state, capacity occupancy, payment-pending holds and waitlist | Feature 04 availability, Feature 06/07 payment handoff, Feature 11 chat permissions |
| 06 Budget Calculator | Itemized cost records, budget versions, per-person contribution requirement and installment schedule | Feature 04 display, Feature 05 payment requirement, Feature 07 collection |
| 07 Payments & Contributions | Payment intents/attempts, provider callbacks, confirmed settlement/refund events and contribution status | Feature 05 confirmation, Feature 08 ledger, Feature 09 payouts |
| 08 Financial Ledger | Ledger accounts, immutable debit/credit entries and reconciliation records | Payments, refunds, payouts and finance reporting |
| 09 Withdrawal Requests & Voting | Payout request state, supporting documentation references, eligible voter set and approval results | Feature 07 execution boundary and notifications |
| 10 Fund custody/disbursement | External regulated/provider arrangement; platform orchestration subject to legal approval | Payment provider, Feature 07 and 09 |
| 11 Public Lobby & Crew Chat | Lobby/chat membership and conversation access policies | Feature 04 listing, Feature 05 confirmed memberships, Feature 01 identity |
| 12 Admin Dashboard & Reporting | Administrative workflows, moderation actions, report review and operational summaries | All modules through authorized service contracts |
| 13 Photo Media | Erand-photo association/order in Feature 04; media object lifecycle through shared media integration | Feature 04 and shared media provider |

## 3.4 Cross-feature communication

Modules in the modular monolith should call explicit service interfaces for synchronous operations and use versioned domain events for asynchronous workflows. A module must not depend on another module's private repository or internal ORM implementation.

Where an event follows a database write, the domain update and outbox row shall be committed in the same transaction. Event consumers must deduplicate by event ID/source reference and apply state transitions idempotently.

# 4. Functional requirements

The requirements below define the system-level behaviour. Detailed endpoint schemas, state diagrams and field-level validation are in the corresponding Feature 01–05 specifications and will be elaborated for later features.

## 4.1 Feature 01 — Registration and Authentication (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-AUTH-001 | The system shall allow a user to register or sign in using a phone number and SMS OTP as the primary Kenya-first flow. | MVP |
| FR-AUTH-002 | The system shall normalize supported phone numbers to E.164 format before creating or looking up an account. | MVP |
| FR-AUTH-003 | OTP challenges shall have a configured expiry, attempt limit, resend cooldown and atomic one-time consumption. | MVP |
| FR-AUTH-004 | The system shall support Google OAuth as an alternative sign-in method using a secure authorization-code flow with PKCE and validated identity tokens. | MVP |
| FR-AUTH-005 | Google identity shall be linked to an Erands account using the provider's stable subject identifier; accounts shall not be silently merged using email match alone. | MVP |
| FR-AUTH-006 | The system shall provide short-lived access credentials and revocable/rotated refresh sessions. | MVP |
| FR-AUTH-007 | The system shall support logout of the current session and revocation of all active sessions for a user. | MVP |
| FR-AUTH-008 | The backend shall enforce account status and authorization on protected requests; frontend state shall not be trusted as proof of access. | MVP |
| FR-AUTH-009 | Authentication endpoints shall use shared API rate limiting and avoid account enumeration through response differences. | MVP |
| FR-AUTH-010 | OTP secrets, reusable tokens and provider secrets shall not be written to application logs. | MVP |

**Acceptance summary:** A user can sign up/sign in through OTP or Google, resolve to one account, obtain a protected session, refresh/revoke that session and receive consistent server-side authorization decisions. Invalid, expired, replayed or rate-limited challenges are rejected.

## 4.2 Feature 02 — User Profiles and Vibe Cards (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-PRO-001 | The system shall allow an authenticated user to create and maintain a profile associated with the Feature 01 user ID. | MVP |
| FR-PRO-002 | A profile shall support approved public fields such as display name, profile photo reference, bio, county/city and travel interests. Exact required/optional fields are defined in Feature 02. | MVP |
| FR-PRO-003 | The system shall allow a user to select and update travel interest tags such as hiking, museums and road trips. | MVP |
| FR-PRO-004 | The system shall expose a public-safe Vibe Card projection according to profile visibility and viewer permissions. | MVP |
| FR-PRO-005 | Verification badges displayed on a Vibe Card shall be sourced from Feature 03 and shall not be inferred from self-reported profile content. | MVP |
| FR-PRO-006 | Trip-history information displayed on a profile shall be sourced from the owning trip/participant modules. | MVP |
| FR-PRO-007 | Private contact details, identity-document data, biometric data and non-public profile fields shall not be returned in public Vibe Card responses. | MVP |
| FR-PRO-008 | A calculated public reliability score shall not be a release requirement for MVP. | Phase 2 |

**Acceptance summary:** A user can set up and edit a profile, manage interest tags and view an authorized public Vibe Card. Profile API responses expose only fields allowed by the visibility policy and source verification status from Feature 03.

## 4.3 Feature 03 — Phone and Identity Verification (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-VER-001 | The system shall represent Tier 1 phone verification separately from Tier 2 identity verification. | MVP |
| FR-VER-002 | Tier 1 shall be established by successful phone OTP verification through Feature 01. | MVP |
| FR-VER-003 | Tier 2 shall support National ID or passport document verification paired with selfie/liveness checks through an approved provider. | MVP, provider-dependent |
| FR-VER-004 | The KYC provider shall be selected during implementation after a documented proof-of-concept, coverage, accuracy, privacy, security, operational and cost evaluation. | MVP, decision pending |
| FR-VER-005 | Provider-specific request/response formats shall be hidden behind a provider adapter so the business workflow does not depend on one vendor. | MVP |
| FR-VER-006 | Provider callbacks shall be authenticated, correlated to a verification case, deduplicated and processed idempotently. | MVP |
| FR-VER-007 | Tier 2 status shall be required for hosting an Erand and approving Money Bank payouts, consistent with the original PRD, unless the owner approves a documented policy change. | MVP |
| FR-VER-008 | Only Feature 03 shall own authoritative verification cases and verification status. Other features may consume approved status projections. | MVP |
| FR-VER-009 | Identity images and biometric data shall be minimized, protected and retained only under a documented purpose/retention policy. | MVP |
| FR-VER-010 | Manual review and appeal paths shall be defined for inconclusive or failed verification outcomes. | MVP; workflow details to confirm |

**Acceptance summary:** Verification cases can be created, submitted to an approved provider, updated through validated callbacks and surfaced as authoritative tier statuses. Provider failure or inconclusive outcomes do not grant verification.

## 4.4 Feature 04 — Erand Creation and Discovery (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-ERA-001 | An eligible Tier 2 host shall be able to create an Erand draft. | MVP |
| FR-ERA-002 | An Erand shall capture title, summary/description, category, destination/locality, start/end date and time, capacity limit and relevant publication settings. | MVP |
| FR-ERA-003 | The system shall provide a multi-step host flow for entering trip details, adding photos, configuring budget details through Feature 06 and reviewing the listing before publication. | MVP |
| FR-ERA-004 | The MVP shall support up to five photos per Erand. Feature 04 owns their order and cover designation; shared media integration owns file storage and delivery. | MVP |
| FR-ERA-005 | Video preview uploads shall be deferred from MVP. | Phase 2 |
| FR-ERA-006 | The system shall support draft, published, unpublished/cancelled and archived lifecycle states with auditable transitions. | MVP |
| FR-ERA-007 | The system shall publish an Erand to public discovery only after required validation, host eligibility, media/budget readiness and moderation policy checks pass. | MVP |
| FR-ERA-008 | Explorers shall be able to browse and filter published public Erands by supported categories, destination/locality, dates and budget range where a budget summary is available. | MVP |
| FR-ERA-009 | The discovery feed shall support deterministic ordering and cursor-based pagination. | MVP |
| FR-ERA-010 | Nearby discovery may use PostGIS and explicit user-provided or permission-granted coordinates; precise live location shall not be collected by default. | MVP, geolocation permission-dependent |
| FR-ERA-011 | Discovery cards shall display a listing summary, dates, destination, price summary, host public profile/verification badge and filled/available slot projection. | MVP |
| FR-ERA-012 | Price and occupancy values shown in a discovery card shall be read from the owning modules (Feature 06 and Feature 05); cached values are informational only. | MVP |
| FR-ERA-013 | The discovery slot counter shall never be treated as a reservation. A join action shall revalidate capacity through Feature 05. | MVP |
| FR-ERA-014 | Private/invite-only listings and boosted placement shall be deferred with Erands Pro. | Phase 2 |

**Acceptance summary:** An eligible host can save and publish a validated Erand; an explorer can search/filter public listings and open details. Capacity and pricing values come from the authoritative owning feature and may be refreshed/invalidate caches.

## 4.5 Feature 05 — Join Requests and Participant Management (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-PAR-001 | An active Tier 1 Explorer shall be able to submit a join request for an eligible published Erand. | MVP |
| FR-PAR-002 | The system shall prevent a host from applying to their own Erand and shall prevent duplicate active memberships for the same user/Erand. | MVP |
| FR-PAR-003 | The system shall support the configured host approval mode, including automatic approval or host review, with final entitlement policy confirmed by the owner. | MVP; policy decision pending |
| FR-PAR-004 | Host approval/rejection shall be authorized by Erand ownership and protected against stale concurrent decisions. | MVP |
| FR-PAR-005 | Feature 05 shall own join-request, membership, capacity-hold, participant and waitlist records. | MVP |
| FR-PAR-006 | Feature 04 owns maximum capacity; Feature 05 owns confirmed and held occupancy. | MVP |
| FR-PAR-007 | At all times, `confirmed_count + held_count <= capacity_limit` shall hold for every Erand. | MVP; release invariant |
| FR-PAR-008 | Capacity allocation shall be performed in a short PostgreSQL transaction using appropriate row-level locking and database constraints. Redis counters shall not be authoritative for slot allocation. | MVP |
| FR-PAR-009 | A payment-pending membership shall not become confirmed based on browser state, a payment prompt return or a client-supplied flag. | MVP |
| FR-PAR-010 | Only a verified, idempotent settlement event from Feature 07 may confirm a participant, except for a separately documented and authorized non-payment exception. | MVP |
| FR-PAR-011 | The system shall support an opt-in FIFO waitlist when waitlisting is enabled and the Erand is full. | MVP; activation policy pending |
| FR-PAR-012 | Waitlist offers and payment holds shall expire according to configurable owner-approved policies. | MVP; durations pending |
| FR-PAR-013 | An expired or declined waitlist offer shall release its hold and allow the next eligible FIFO applicant to be offered the slot. The same attempt shall not be silently re-queued. | MVP |
| FR-PAR-014 | A participant withdrawal/cancellation shall invoke the owning financial policy/payment contract where contributions have been collected; Feature 05 shall not calculate refunds or edit ledger entries. | MVP |
| FR-PAR-015 | Feature 05 shall publish versioned occupancy projections/events for Feature 04 discovery. | MVP |
| FR-PAR-016 | Participant confirmation events shall be consumable by Feature 11 for Crew Chat access. | MVP |

**Acceptance summary:** Duplicate membership and overbooking tests pass under concurrency. The only path to a paid confirmed participant is a validated settlement event or a documented policy exception. Waitlist promotion is deterministic, recoverable and idempotent.

## 4.6 Feature 06 — Budget Calculator (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-BUD-001 | A host shall be able to enter itemized trip costs using at least the original PRD categories: transport, park/entry fees, accommodation and food/miscellaneous. | MVP |
| FR-BUD-002 | The system shall calculate a per-person budget/contribution target using the owner-approved cost allocation and participant-count rules. | MVP; formula approval pending |
| FR-BUD-003 | The host shall be able to configure a one-time full-payment requirement or installment milestones. | MVP |
| FR-BUD-004 | Installment requirements shall include amount/percentage, due date/time and milestone order, validated to prevent invalid totals or impossible dates. | MVP |
| FR-BUD-005 | Budget changes after participants have committed shall be versioned and shall trigger an approved change-impact policy. | MVP; policy details pending |
| FR-BUD-006 | Feature 06 shall be the source of truth for price summaries and initial contribution requirements consumed by Features 04, 05 and 07. | MVP |

**Acceptance summary:** A host can create a valid budget and payment schedule; the system returns a deterministic, versioned per-person and initial-contribution requirement. Changes are traceable and do not silently alter an existing participant commitment.

## 4.7 Feature 07 — Payment Integration and Contribution Tracking (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-PAY-001 | The system shall support an approved payment-provider integration for M-Pesa-oriented contribution collection, including STK Push where supported. | MVP, provider-dependent |
| FR-PAY-002 | Payment initiation shall use an idempotent payment reference linked to the user, Erand, membership and Feature 06 payment requirement. | MVP |
| FR-PAY-003 | Payment success shall be determined by a verified provider callback/status confirmation, not by the client redirect or user declaration. | MVP |
| FR-PAY-004 | Provider callbacks shall be authenticated, validated, correlated, deduplicated and processed idempotently. | MVP |
| FR-PAY-005 | The system shall maintain payment-attempt and contribution states including pending, successful, failed, expired, refunded or reversed as applicable to the provider contract. | MVP |
| FR-PAY-006 | Contribution status shall be available to the participant, host and Money Bank view according to role and privacy rules. | MVP |
| FR-PAY-007 | Refund execution and fee treatment shall follow an owner-approved financial policy and the selected provider's actual capabilities. | MVP, policy/provider gate |
| FR-PAY-008 | The payment module shall publish trusted settlement/refund events for Feature 05 and Feature 08. | MVP |

**Acceptance summary:** Test and live payment callbacks cannot double-credit a contribution; duplicate callbacks return idempotent outcomes; payment failures never create false participant confirmation.

## 4.8 Feature 08 — Financial Ledger (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-LED-001 | The system shall maintain a double-entry ledger for financial movements associated with Erand contributions, fees, refunds and payouts. | MVP |
| FR-LED-002 | Each posted journal transaction shall balance: total debits shall equal total credits in the relevant currency. | MVP |
| FR-LED-003 | Posted ledger entries shall be immutable. Corrections shall use compensating/reversal entries rather than destructive updates. | MVP |
| FR-LED-004 | Ledger posting shall be idempotent against the source payment/payout/refund reference. | MVP |
| FR-LED-005 | The system shall support traceable transaction references, timestamps, currency and reconciliation status. | MVP |
| FR-LED-006 | Derived balances shall be calculated from posted ledger entries or controlled projections, not maintained as an independently mutable balance-only field. | MVP |

**Acceptance summary:** Every financial event can be reconciled to a source event and ledger journal; journal balance checks and duplicate-event tests pass.

## 4.9 Feature 09 — Withdrawal Requests and Voting (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-PAYOUT-001 | An authorized host shall be able to create a payout request linked to an Erand and a purpose/amount/recipient reference. | MVP |
| FR-PAYOUT-002 | A payout request shall include supporting documentation or a provider-approved supporting reference where required. | MVP |
| FR-PAYOUT-003 | Eligible paid participants shall be able to approve or reject a request through authenticated actions. | MVP |
| FR-PAYOUT-004 | The backend shall calculate eligible voters and approval thresholds using an owner-approved governance policy; the client shall not submit the final approval percentage. | MVP |
| FR-PAYOUT-005 | Votes shall be unique per eligible voter/request, auditable and idempotent. | MVP |
| FR-PAYOUT-006 | Payout beneficiaries and conflicted actors shall be handled according to an owner-approved conflict-of-interest rule. | MVP; exact rule pending |
| FR-PAYOUT-007 | The system shall not trigger actual automated disbursement until the custody/provider/legal gate is approved. | Conditional |

The original PRD proposes a 70% approval threshold among paid members for open groups and unanimous approval for private squads. This is retained as a product proposal, not treated as a final executable rule until the owner confirms voter denominator, quorum, timeout, beneficiary exclusion and the private-group release scope.

## 4.10 Feature 10 — Actual fund custody and disbursement (Conditional)

| ID | Requirement | Priority |
|---|---|---|
| FR-CUST-001 | The system shall document the legal and provider arrangement identifying who receives, safeguards, holds, refunds and disburses contributed funds. | Conditional release gate |
| FR-CUST-002 | Erands shall not represent itself as holding regulated escrow or customer funds unless the legal and licensing basis and provider contracts explicitly support that arrangement. | Conditional release gate |
| FR-CUST-003 | Actual payouts shall only be initiated through the approved provider/custody workflow after required governance, compliance and reconciliation checks pass. | Conditional |
| FR-CUST-004 | The platform shall preserve an auditable reference between payout authorization, provider execution and ledger posting. | Conditional |

The MVP may implement contribution tracking, ledger records, payout request creation and voting interface while live custody/disbursement remains disabled pending approval.

## 4.11 Feature 11 — Public Lobby and Crew Chat (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-SOC-001 | Each published Erand shall expose a public Q&A lobby for prospective participants, subject to authentication and moderation rules. | MVP |
| FR-SOC-002 | The system shall provision or authorize a private Crew Chat for a confirmed participant according to the membership-confirmation event from Feature 05. | MVP |
| FR-SOC-003 | Chat access shall be checked server-side against Erand membership and current account state. | MVP |
| FR-SOC-004 | Users shall be able to report or block abusive users/content using the moderation contract. | MVP, exact UX/policy to confirm |
| FR-SOC-005 | One-to-one DMs, Vibe Requests and advanced social matching shall be deferred. | Phase 2 |

## 4.12 Feature 12 — Admin Dashboard and Reporting (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-ADM-001 | Authorized administrators shall have a restricted dashboard for platform-level operational views. | MVP |
| FR-ADM-002 | Administrators shall be able to review user/listing reports and take authorized moderation actions. | MVP |
| FR-ADM-003 | Sensitive administrative actions shall be recorded in an audit trail with actor, action, target, timestamp and reason where applicable. | MVP |
| FR-ADM-004 | Administrative data access shall follow least-privilege role policies and shall not expose raw identity/biometric data by default. | MVP |
| FR-ADM-005 | Reporting shall distinguish source-of-truth financial and participant data from cached/projection data. | MVP |

## 4.13 Feature 13 — Photo media (MVP)

| ID | Requirement | Priority |
|---|---|---|
| FR-MEDIA-001 | The system shall support up to five photos per Erand in the MVP. | MVP |
| FR-MEDIA-002 | Feature 04 shall own media association, ordering and cover-photo designation; the shared media integration shall own bytes, storage, delivery URLs and provider-specific operations. | MVP |
| FR-MEDIA-003 | Uploads shall validate allowed file type, size, actual file signature and access permissions. Exact size limit is a configuration/owner decision. | MVP |
| FR-MEDIA-004 | Public listing responses shall expose only approved delivery URLs/derivatives and shall not expose internal storage keys. | MVP |
| FR-MEDIA-005 | Video preview upload/playback is deferred to Phase 2. | Phase 2 |

## 4.14 Notifications (cross-cutting MVP capability)

| ID | Requirement | Priority |
|---|---|---|
| FR-NOT-001 | The system shall notify relevant users about join decisions, payment milestones, payout votes, important Erand changes and chat activity. | MVP |
| FR-NOT-002 | Notification delivery shall use the shared asynchronous processing capability and configured provider adapters. | MVP |
| FR-NOT-003 | Failed notification delivery shall be retryable and shall not roll back an already committed business transaction. | MVP |
| FR-NOT-004 | Notification payloads shall avoid exposing private identity, payment or sensitive trip data in lock-screen previews unless specifically authorized. | MVP |

# 5. External interface requirements

## 5.1 User interface requirements

1. The first-release React interface should be responsive and usable on common mobile screen sizes and desktop browsers.
2. Forms shall provide field-level validation, clear error messages and server-returned state.
3. Long operations such as upload, KYC, payment initiation and provider waits shall display progress/pending states without implying success before backend confirmation.
4. Discovery cards shall clearly distinguish informational slot availability from a confirmed reservation.
5. Host and Explorer journeys shall surface different actions according to role, account state and verification status.
6. Error states shall be accessible and actionable; the interface shall not hide a failed payment, verification or request decision.
7. The specific native mobile requirement is TBD. A responsive web/PWA is the recommended initial interpretation, subject to owner confirmation.

## 5.2 Software interfaces

| Interface | Direction | Required behaviour |
|---|---|---|
| React ↔ FastAPI REST API | Both | Versioned JSON API over HTTPS; standard error envelope; server-side authorization |
| FastAPI ↔ PostgreSQL | Backend to DB | SQLAlchemy transactions; PgBouncer transaction pool for application runtime |
| FastAPI ↔ Redis | Backend to cache/state | Shared client, namespaced keys, TTL/invalidation, atomic rate-limit operations |
| FastAPI/Celery ↔ SMS provider | Outbound | OTP delivery via adapter; delivery status/retry handling |
| FastAPI ↔ Google OAuth | Both | Authorization code + PKCE; strict callback and token validation |
| FastAPI ↔ KYC provider | Both | Verification initiation, status retrieval and authenticated callback handling behind adapter |
| FastAPI ↔ payment provider | Both | Payment initiation, status, callback/webhook, refund and conditional disbursement operations |
| React/FastAPI ↔ media provider | Both | Authorized upload, validated asset association, secure delivery URLs |
| FastAPI ↔ chat provider | Both | Conversation provisioning, membership access and event synchronization |
| Celery ↔ notification provider | Outbound | Asynchronous SMS/email/push/web notification delivery according to selected channels |

## 5.3 Communications requirements

- All client-to-server production traffic shall use HTTPS.
- API requests and responses shall use UTF-8 JSON unless a provider upload protocol requires a separate upload channel.
- Webhook endpoints shall authenticate provider messages using the provider's supported signature/HMAC/mTLS mechanism and validate timestamps/replay conditions where available.
- Provider requests shall use timeouts, bounded retries and idempotency/correlation identifiers.
- Secrets shall be stored outside the Git repository and rotated under controlled procedures.
- CORS shall use explicit trusted origins; wildcard origins shall not be combined with credentialed requests.

# 6. Data requirements and ownership

## 6.1 Data ownership rules

Each feature owns its tables and business rules. Other modules should consume service contracts, event contracts or explicitly defined read projections. A shared database does not mean every module may write every table.

| Data area | Owning feature | Typical records |
|---|---|---|
| Accounts and sessions | 01 | Users, provider identities, sessions, authentication audit events |
| Profiles | 02 | User profiles, travel interests, profile-interest relations and visibility settings |
| Verification | 03 | Verification cases, provider references, status history and reviewer decisions |
| Erand listing | 04 | Erands, categories, media associations and status history |
| Membership/capacity | 05 | Join requests, memberships, capacity state, membership events and waitlist |
| Budget | 06 | Budget versions, itemized cost entries, allocation and installment requirements |
| Payments | 07 | Payment intents, attempts, provider events, contributions and refund references |
| Ledger | 08 | Ledger accounts, journal transactions, debit/credit entries and reconciliation |
| Payout governance | 09 | Payout requests, eligible voter snapshots, votes and governance results |
| Messaging | 11 | Lobby/chat metadata or provider references and access relationships |
| Administration | 12 | Reports, moderation actions, audit and admin workflow metadata |
| Media objects | Shared media integration | Object bytes, derivatives, storage metadata and access controls |

## 6.2 Data integrity requirements

1. Use primary and foreign keys for owned relationships.
2. Use unique constraints to prevent duplicate account identities, provider callbacks, active memberships and idempotency references where applicable.
3. Use database CHECK constraints for simple durable invariants such as positive capacity and valid date ordering.
4. Use row-level locking/transactional updates for concurrent capacity allocation.
5. Use a single central Alembic migration history.
6. Store timestamps in UTC using timezone-aware database fields; store the relevant IANA timezone where user-facing dates require it.
7. Use immutable history/event records for material verification, membership, payment, ledger and administrative state changes.
8. Use soft lifecycle transitions for published Erands and financial records where deletion would break auditability or references.
9. Define retention, deletion, anonymization and export rules before production launch.

## 6.3 Data classification

| Classification | Examples | Handling |
|---|---|---|
| Public | Published Erand title/summary, approved destination display, public host Vibe Card fields | May be exposed through public API after moderation and visibility checks |
| Internal | Draft Erands, host management views, participant status, admin reports | Authenticated and role-scoped access only |
| Confidential | Phone number, email, payment references, account/session identifiers | Least-privilege access, transport/storage protection and redacted logs |
| Sensitive / special-risk | National ID/passport data, selfie/liveness artifacts, biometric/provider decision data, private location | Strict purpose limitation, access control, minimum retention, approved provider/legal safeguards and DPIA where applicable |

## 6.4 Privacy and retention

The product shall collect only data needed for defined product or legal purposes. Public Vibe Cards shall not expose identity-document images, biometric evidence, private phone numbers or non-public addresses. The KYC provider selection shall include data location, subprocessors, retention, deletion, access, incident response and cross-border transfer due diligence.

Specific retention periods, user data export/deletion procedures, legal hold exceptions and age/minimum-age policy are TBD and must be approved before production processing of live identity data.

# 7. Business rules and state invariants

## 7.1 Identity and access rules

- Phone OTP is the primary sign-in method for the Kenya-first launch.
- Google OAuth is an alternative authentication method; Google authentication does not itself satisfy phone verification.
- Tier 1 means the phone number has been verified.
- Tier 2 means required identity verification has reached the approved verified state.
- The original PRD requires Tier 2 for hosting and approving Money Bank payouts.
- Role and account-status checks occur on the backend for every protected operation.

## 7.2 Erand lifecycle rules

- A host can save incomplete data as a draft.
- Publication requires the configured mandatory fields and policy checks to pass.
- Public discovery returns only eligible public/published listings.
- Drafts and unpublished listings are not visible to ordinary explorers.
- Published listings are not destructively deleted where doing so would break participant or financial history; cancellation/unpublication is recorded as a state transition.
- Feature 04 owns the capacity limit, but not the actual occupancy count.

## 7.3 Participant capacity rules

For every Erand:

`confirmed_count + held_count <= capacity_limit`

- `PAYMENT_PENDING`, `CONFIRMED` and `WAITLIST_OFFERED` are capacity-consuming states according to Feature 05's state model; exact counter treatment for an offered hold shall be consistent with the implemented model.
- `PENDING_REVIEW` and `WAITLISTED` do not consume a slot.
- A slot is claimed using a PostgreSQL transaction/row lock; Redis is not the seat authority.
- A stale discovery counter is not a reservation.
- A participant cannot become `CONFIRMED` solely because the browser reports payment success.
- Late or duplicate payment settlement must be reconciled without reclaiming a slot already reassigned to another participant; refund/manual review follows the approved policy.
- Capacity reduction below confirmed plus held occupancy must be rejected or handled through an explicit owner-approved participant-impact process.

## 7.4 Payment and financial rules

- The provider callback/status confirmation is the authoritative source for payment settlement.
- Provider events and internal financial operations are idempotent.
- The financial ledger uses double-entry records; posted entries are immutable.
- Refunds/reversals use compensating entries and provider operations, not deletion of historical payment records.
- Contribution collection and fund custody are distinct concerns. An integration that can initiate a collection does not automatically authorize Erands to hold pooled funds or operate conditional escrow.
- Actual fund custody/disbursement remains gated by legal/provider clearance.

## 7.5 Payout voting rules

The original PRD proposes a 70% approval threshold among paid participants for open groups and unanimity for private squads. The implementation shall not hard-code a final rule until the owner confirms:

- eligible voter denominator and snapshot timing;
- whether all paid members or only currently confirmed paid members vote;
- quorum and timeout handling;
- whether abstentions count against the threshold;
- treatment of the payout beneficiary/host as a voter;
- dispute and evidence requirements;
- what happens when a vote fails or expires;
- whether private-group unanimous voting is deferred together with private groups.

# 8. Non-functional requirements

Numeric service-level objectives not explicitly approved in the product brief remain to be established through load testing and owner review. These requirements define the mandatory quality attributes and verification approach without pretending that unmeasured capacity or uptime guarantees already exist.

## 8.1 Performance and scalability

| ID | Requirement | Verification |
|---|---|---|
| NFR-PERF-001 | The UI shall remain usable on common mobile viewport sizes and constrained network conditions. | Responsive and network-throttling tests |
| NFR-PERF-002 | Discovery shall use pagination and indexed filters rather than returning an unbounded listing set. | API and query-plan tests |
| NFR-PERF-003 | Feed reads may use shared Redis caching with feature-defined TTL and invalidation rules. | Cache hit/miss and invalidation tests |
| NFR-PERF-004 | Slot availability may be cached for display but must be revalidated transactionally during join/approval. | Concurrency and stale-cache tests |
| NFR-PERF-005 | PgBouncer shall control/reuse PostgreSQL connections under application load. Pool sizes shall be set from measured workloads, not assumed user counts. | Pool monitoring and load tests |
| NFR-PERF-006 | Asynchronous provider calls, notifications, media tasks and scheduled expiry work shall use shared Celery workers where appropriate. | Queue delay, retry and idempotency tests |
| NFR-PERF-007 | Production p95/p99 latency, concurrency, throughput and database connection budgets shall be approved after representative load tests. | Performance report and owner sign-off |

## 8.2 Availability and recoverability

| ID | Requirement | Verification |
|---|---|---|
| NFR-AVL-001 | The application shall fail safely when PostgreSQL/PgBouncer is unavailable; no success response may be returned for an uncommitted critical state change. | Fault-injection tests |
| NFR-AVL-002 | Redis failure shall not silently bypass mandatory rate limits. Cache bypass is permitted only under a documented endpoint-specific policy. | Dependency outage tests |
| NFR-AVL-003 | Celery task failures shall be retryable and recoverable from durable outbox/scheduled state where business events must not be lost. | Worker restart/replay tests |
| NFR-AVL-004 | The production service shall have monitored database backups and a documented restore procedure. | Restore drill |
| NFR-AVL-005 | Uptime SLA, backup cadence, RPO and RTO shall be approved before production launch. | Operations sign-off |

## 8.3 Security

| ID | Requirement | Verification |
|---|---|---|
| NFR-SEC-001 | Production client/API traffic shall use HTTPS. | Deployment/security scan |
| NFR-SEC-002 | Authorization shall be enforced in FastAPI; hiding a frontend control is insufficient. | Negative authorization tests |
| NFR-SEC-003 | Authentication shall protect OTP, OAuth, account linking and session refresh against replay, brute force and token theft. | Security tests and review |
| NFR-SEC-004 | Provider callbacks/webhooks shall be authenticated, correlated and idempotent. | Forged/replayed callback tests |
| NFR-SEC-005 | Secrets shall not be committed to Git or emitted in logs. | Secret scanning and log review |
| NFR-SEC-006 | Uploaded media shall be validated by file signature/type, size and authorization; internal storage keys shall not be public. | Upload abuse tests |
| NFR-SEC-007 | Administrative and financial actions shall be auditable. | Audit trail tests |
| NFR-SEC-008 | Database connections, Redis and internal service endpoints shall be network-restricted and authenticated in deployed environments. | Infrastructure security review |

## 8.4 Privacy and compliance

| ID | Requirement | Verification |
|---|---|---|
| NFR-PRIV-001 | The system shall apply data minimization and purpose limitation to profile, identity, location and payment data. | Privacy review |
| NFR-PRIV-002 | Sensitive identity/biometric records shall have restricted access and approved retention/deletion controls. | Access review and data lifecycle tests |
| NFR-PRIV-003 | KYC provider onboarding shall include due diligence on processing purpose, data residency, subprocessors, retention, deletion, security and cross-border handling. | Provider assessment record |
| NFR-PRIV-004 | A DPIA and relevant legal/privacy review shall be completed before live biometric/identity processing where required. | Compliance release gate |
| NFR-PRIV-005 | Public profile and discovery endpoints shall return only approved public-safe data. | API privacy tests |

## 8.5 Reliability and data integrity

- Critical database state transitions shall use transactions and constraints.
- Events and webhooks shall be idempotent.
- Financial records shall be immutable once posted.
- Capacity counters shall be reconcilable from memberships/holds.
- Cached projections shall have an owner, freshness policy and invalidation mechanism.
- A stale cache shall never override the owning module's transactional decision.

## 8.6 Maintainability and extensibility

- Backend code shall follow the modular-monolith feature boundaries.
- Shared infrastructure shall be centralized and reused.
- Provider adapters shall isolate vendor-specific behaviour.
- API schemas and event payloads shall be versioned where compatibility requires it.
- Requirements and feature specifications shall be updated when business behaviour changes.
- Automated tests shall cover critical invariants and failure modes.

## 8.7 Accessibility and usability

The UI should follow accessible form, focus, contrast, label, keyboard and screen-reader practices. A formal WCAG conformance target and supported browser/device matrix are TBD and should be confirmed before acceptance testing.

# 9. API and integration conventions

## 9.1 API conventions

- Base path: `/api/v1`.
- REST resource naming and JSON request/response schemas shall be consistent.
- Authentication uses the shared Feature 01 context.
- Errors shall use a consistent envelope with a stable error code and human-readable message.
- Create/payment/verification operations that may be retried shall accept or derive an idempotency/correlation key.
- Cursor/keyset pagination shall be used for feed and potentially large list endpoints.
- Public endpoints must explicitly select public-safe response fields.
- Provider-specific responses shall be normalized into internal domain events/results.

## 9.2 Illustrative endpoint map

Exact endpoint contracts are maintained in the feature specifications/OpenAPI implementation. The following is a high-level resource map, not a complete generated API contract.

| Feature | Example API resources |
|---|---|
| Authentication | `/auth/otp/request`, `/auth/otp/verify`, `/auth/google/start`, `/auth/refresh`, `/auth/logout`, `/auth/me` |
| Profiles | `/profiles/me`, `/profiles/me/interests`, `/profiles/{user_id}/vibe-card` |
| Verification | `/verification/me`, `/verification/cases`, `/verification/provider-callbacks/{provider}` |
| Erands | `/erands`, `/erands/{id}`, `/erands/{id}/publish`, `/erands/{id}/photos`, `/erand-categories` |
| Participants | `/erands/{id}/join-requests`, `/erands/{id}/participants`, `/erands/{id}/availability`, `/me/erand-memberships` |
| Budget | `/erands/{id}/budget`, `/erands/{id}/budget/requirements`, `/budgets/{id}/versions` |
| Payments | `/payments/intents`, `/payments/{id}`, `/webhooks/payments/{provider}` |
| Ledger | `/erands/{id}/ledger`, `/ledger/transactions/{id}` |
| Payouts | `/erands/{id}/payout-requests`, `/payouts/{id}/votes` |
| Social | `/erands/{id}/lobby`, `/erands/{id}/crew-chat` |
| Admin | `/admin/reports`, `/admin/users`, `/admin/erands`, `/admin/audit-events` |

# 10. Verification and acceptance strategy

## 10.1 Test levels

| Test level | Scope | Expected evidence |
|---|---|---|
| Unit | Validators, domain services, state transitions and pure calculations | Automated test results |
| API/component integration | Feature routes, authentication dependencies, repositories and adapters | HTTP/API integration tests |
| Database integration | Constraints, migrations, transactions, indexes and row locking | PostgreSQL-backed test results |
| Provider sandbox | SMS, Google OAuth, KYC, payment, media and chat | Sandbox test evidence and callback fixtures |
| Cross-feature integration | Auth → profile/KYC → Erand → participant → budget/payment → ledger/social | End-to-end integration scenarios |
| Concurrency | Final-slot requests, duplicate membership, callback replay and payout voting | Race-condition test report |
| Security | IDOR, authorization bypass, token theft, forged webhooks, rate-limit bypass and data exposure | Security test report |
| Performance | Discovery, profile projection, join flow, connection pool and worker queues | Load-test report and approved SLOs |
| Recovery | Redis/Postgres/PgBouncer outage, Celery restart, provider delay and replay | Recovery/fault-injection report |
| User acceptance | Host, Explorer and administrator journeys | Product-owner acceptance sign-off |

## 10.2 System-level release gates

The MVP shall not be considered ready for launch until:

1. Core authentication, account-state enforcement and session revocation work end to end.
2. Tier 1 and Tier 2 status are authoritative, auditable and enforced where required.
3. Hosts can create/publish valid Erands and Explorers can discover them.
4. Capacity invariants hold under concurrent join requests and waitlist promotion.
5. Budget and initial payment requirements are versioned and consistently consumed by payments/participants.
6. Payment callbacks are authenticated and idempotent; failed or pending payments do not create confirmed participants.
7. Financial transactions reconcile to balanced ledger records.
8. Payout voting works according to approved governance rules; actual disbursement remains disabled unless the legal/provider gate has passed.
9. Public Lobby and confirmed-participant Crew Chat permissions are enforced.
10. Admin actions are authorized and audited.
11. Backups, monitoring, incident procedures, security review and privacy/compliance release gates are complete.

# 11. Release scope and prioritization

## 11.1 Current MVP scope

| Feature no. | Feature | Release status |
|---:|---|---|
| 01 | Registration and Authentication | MVP — detailed specification prepared |
| 02 | User Profiles and Vibe Cards | MVP — detailed specification prepared |
| 03 | Phone and Identity Verification | MVP — detailed specification prepared; provider selection pending implementation evaluation |
| 04 | Erand Creation and Discovery | MVP — detailed specification prepared |
| 05 | Join Requests and Participant Management | MVP — detailed specification prepared |
| 06 | Budget Calculator | MVP — specification pending |
| 07 | Payment Integration and Contribution Tracking | MVP — specification pending; provider/legal dependencies |
| 08 | Financial Ledger | MVP — specification pending |
| 09 | Withdrawal Requests and Voting Interface | MVP — specification pending; governance policies pending |
| 10 | Actual Fund Custody and Disbursement | Conditional — legal/provider clearance required |
| 11 | Public Lobby and Crew Chat | MVP — specification pending |
| 12 | Admin Dashboard and Reporting | MVP — specification pending |
| 13 | Photo Media | MVP — included in Feature 04/shared media boundary |

## 11.2 Explicit Phase 2 deferrals

- Video previews (the original PRD's two clips up to 30 seconds per Erand are not part of current MVP scope).
- One-to-one direct messages and Vibe Requests.
- Automated reliability score.
- Erands Pro subscription system and associated paid entitlements.
- Advanced participant qualification filters and age-bracket rules.
- Private/invite-only listings and boosted discovery placement.
- Automated referral wallets.

## 11.3 Delivery timeline

The original product brief proposed a 10–14 week delivery target. Because the project scope and architecture have since been refined and third-party/legal dependencies remain open, this timeline is a planning reference only. The project manager should re-estimate the schedule after Feature 06–12 specifications, provider proof-of-concepts and owner policy decisions are complete.

# 12. Open decisions and risk register

| ID | Decision / risk | Current position | Required action / owner |
|---|---|---|---|
| DEC-001 | First-release client type | Responsive React web/PWA recommended; native mobile requirement not confirmed | Product owner to confirm |
| DEC-002 | SMS provider | Not selected | Developers evaluate delivery, coverage, cost and reliability |
| DEC-003 | KYC provider | Smile ID, Dojah or alternative candidates; none selected | Developers run provider proof-of-concept and compliance review |
| DEC-004 | Payment provider | Paystack Kenya, Pesapal or alternative candidates from original PRD; not selected | Developers/product/legal evaluate actual funds flow, collections, refunds and disbursement |
| DEC-005 | Fund custody and escrow | Actual automated custody/disbursement is conditional | Obtain legal opinion and written provider confirmation before enabling |
| DEC-006 | Budget allocation formula | Categories defined; cost-sharing denominator/rounding/contingency rules not finalized | Product owner/finance to approve formula |
| DEC-007 | Installment policy | Full payment or installments supported conceptually | Owner to approve deposit %, due dates, grace periods and changes |
| DEC-008 | Host review entitlement | Host review workflow is specified; all-host vs paid entitlement unresolved | Product owner to decide |
| DEC-009 | Waitlist policy | FIFO opt-in model recommended | Owner to approve enablement and offer/payment-hold windows |
| DEC-010 | Late payment settlement | Must not reclaim an already reassigned slot automatically | Owner to approve refund/manual review handling |
| DEC-011 | Cancellation/refunds | Feature separation is defined; commercial policy unresolved | Owner/legal/provider to approve policy and fee treatment |
| DEC-012 | Payout voting | Original PRD proposes 70% open-group vote and unanimity for private squads | Owner to approve denominator, quorum, timeouts and beneficiary conflicts |
| DEC-013 | Age/minimum age | Original PRD references age on profile and age filters; current MVP age-filter feature deferred | Owner/privacy reviewer to approve age collection/display/minimum-age rules |
| DEC-014 | Media provider / photo size | Cloudinary or S3+CDN candidates; max image size needs confirmation | Developers evaluate storage/CDN and security |
| DEC-015 | Chat provider | GetStream/Firebase candidates in original PRD | Developers compare permissions, moderation, cost and data processing |
| DEC-016 | Notification channels | Push notifications in original PRD; final web/mobile channels TBD | Product/engineering to define channel/provider |
| DEC-017 | Privacy retention / DPIA | Must be completed before live sensitive data processing | Privacy/legal owner to approve |
| DEC-018 | Production SLOs and recovery | No numerical uptime, p95, RPO or RTO approved | Engineering/operations to propose and owner to sign off |
| DEC-019 | Moderation and appeals | Admin moderation required; detailed content/report policy incomplete | Product owner to approve policy and escalation paths |

# 13. Traceability matrix

| Source / decision | SRS sections / requirement groups |
|---|---|
| Original PRD executive summary: trust, group savings and social travel | Sections 1, 2, 4, 7 |
| Original PRD Module A: phone OTP, Google OAuth, Vibe Card, Tier 1/Tier 2 | FR-AUTH, FR-PRO, FR-VER |
| Original PRD Module B: discovery feed, creator, budget portal, qualification | FR-ERA, FR-PAR, FR-BUD |
| Original PRD Module C: M-Pesa collection, ledger, payout governance and refund cutoffs | FR-PAY, FR-LED, FR-PAYOUT, FR-CUST |
| Original PRD Module D: Public Lobby, Crew Chat, direct messaging | FR-SOC and Phase 2 scope |
| Original PRD Module E: free/pro subscription model | Phase 2 scope and open commercial decisions |
| Later owner-approved platform direction: React frontend and FastAPI backend | Sections 2.4, 2.5, 3 |
| Later approved infrastructure: PgBouncer transaction pooling | Sections 2.5, 3.2, NFR-PERF |
| Later approved infrastructure: Redis caching and API rate limiting | Sections 3.2, 8, 9 |
| Later approved infrastructure: background processing | Sections 3.2, 5.2, 8 |
| Later MVP prioritization: photo uploads MVP; video previews Phase 2 | FR-MEDIA and Section 11 |
| Later MVP prioritization: Public Lobby and Crew Chat MVP; one-to-one messaging Phase 2 | FR-SOC and Section 11 |
| Feature 04: listing lifecycle, discovery, PostGIS option, media associations and price/slot projections | FR-ERA, Sections 3, 6, 9 |
| Feature 05: membership lifecycle, PostgreSQL row locking, FIFO waitlist, settlement handoff and capacity invariant | FR-PAR, Sections 7, 10 |

# 14. Change control and maintenance

- The product owner approves changes to user-facing behaviour, commercial policy, eligibility, financial governance and release scope.
- The technical lead approves architecture changes that affect module boundaries, shared infrastructure, API contracts or data ownership.
- The security/privacy owner reviews changes involving authentication, identity/biometric data, payments, location or administrative access.
- Requirement changes shall update the affected SRS requirement IDs, feature specification, API contract, tests and traceability records.
- Any proposal to duplicate shared infrastructure or split the modular monolith into services must include a measured need, operational impact and migration plan.

---

**Project-wide architecture principle:** Every feature shall be independently understandable and testable, but shall reuse shared platform infrastructure and shall not introduce a duplicate implementation of a capability already approved for Erands.
