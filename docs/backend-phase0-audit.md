# RuralFreight — Phase 0: Frontend–Backend Integration Audit & Backend Architecture Plan

## 1. Frontend Architecture Audit
- **Stack (`frontend/package.json`):** React `19.3.1`, TypeScript `7.0.2`, Vite `8.4.0`, Tailwind CSS `4.3.5`, React Router `7.18.7`, TanStack Query `5.108.4`, Zustand `5.1.0`, React Hook Form `7.92.0`, Zod `4.6.7`, Recharts `3.11.2`, Leaflet `1.9.4`, React Leaflet `5.0.0`.
- **Service Isolation:** All UI pages consume TanStack Query hooks (`src/hooks/*`), which call dedicated service modules (`src/services/*`). Zero pages import mock arrays directly.
- **API Client Boundary:** `src/services/apiClient.ts` defines `API_CONFIG.baseUrl` (`VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'`) and `mode: 'mock' | 'fastapi'`.
- **Auth State (`src/stores/useAuthStore.ts`):** Currently holds a `DEV`-only mock user (`MOCK_USERS_BY_ROLE.business`). In production builds (`!import.meta.env.DEV`), `user` is `null` and `isAuthenticated` is `false`, so `RoleGuard` redirects to `/login`.

## 2. Frontend Page & Workflow Inventory
- **Public (9 routes):** `/` (`LandingPage`), `/about`, `/how-it-works`, `/features`, `/contact`, `/login`, `/register`, `/forgot-password`, `/driver/login`.
- **Business (15 routes):** `dashboard`, `shipments`, `shipments/new` (5-step wizard), `shipments/:id` (with timeline & cancel), `compatible-shipments`, `pooling`, `pooling/:id` (cargo bay + cost allocation + approve/reject), `routes/:id` (interactive Leaflet route planner), `cost-comparison/:id`, `bookings`, `tracking/:id`, `history`, `notifications`, `profile`, `settings`.
- **Transporter (12 routes):** `dashboard` (Fleetora/Moverta 3-col cargo bay + truck list + added loads), `vehicles`, `vehicles/new`, `loads`, `loads/:id`, `route-plans/:id`, `assignments`, `assignments/:id`, `earnings`, `notifications`, `profile`, `settings`.
- **Driver (6 routes):** `dashboard` (mobile-first quick actions + current trip banner), `trips`, `trips/:id` (OTP/photo/signature POD + delay/issue reporting), `navigation/:id`, `history`, `profile`.
- **Admin (12 routes):** `dashboard` (GlobalLink/FreightFlow overview + alerts), `users`, `verification` (approve/reject), `vehicles`, `shipments`, `pooling`, `bookings`, `monitoring`, `complaints`, `notifications`, `analytics`, `settings` (with audit logs).

## 3. Frontend Mock Data Inventory
- `src/data/mockUsers.ts`: 4 role accounts (`business`, `transporter`, `driver`, `admin`).
- `src/data/mockLocations.ts`: 5 Andhra Pradesh hubs (`Guntur`, `Vijayawada`, `Tenali`, `Mangalagiri`, `Narasaraopet`) with `GeoPoint { lat, lng }`.
- `src/data/mockLogistics.ts`: `MOCK_SHIPMENTS`, `MOCK_VEHICLES`, `MOCK_POOLING_GROUPS`, `MOCK_NOTIFICATIONS`.
- `src/data/mockDatabase.ts`: Mutable in-memory store for shipments, vehicles, pooling groups, `driverTrips`, `adminUsers` (with `verificationStatus`).
- `src/services/operationsService.ts`: In-memory `bookingsStore`, `assignmentsStore`, `complaintsStore`, `earningsSeries`, `auditLogs`.

## 4. API Requirements Matrix
| Frontend Service | Required Backend Domain |
| :--- | :--- |
| `authService.ts` | `/api/v1/auth/*` (register, login, refresh, logout, me, password reset) |
| `shipmentService.ts` | `/api/v1/shipments/*` (CRUD, cancel, status history, business ownership) |
| `vehicleService.ts` | `/api/v1/vehicles/*` (CRUD, capacity, availability, transporter ownership) |
| `poolingService.ts` | `/api/v1/compatibility/*` & `/api/v1/pooling/*` (discover, propose, approve/reject, cost allocation) |
| `routeService.ts` | `/api/v1/routes/*` (OR-Tools optimization, stop reorder/edit, distance matrix metadata) |
| `driverTripService.ts` | `/api/v1/driver/trips/*` (trip list, stop status, POD upload/OTP/signature, issue report) |
| `operationsService.ts` | `/api/v1/bookings/*`, `/api/v1/assignments/*`, `/api/v1/tracking/*`, `/api/v1/complaints/*` |
| `notificationService.ts` | `/api/v1/notifications/*` (list, unread count, mark read) |
| `dashboardService.ts` | `/api/v1/analytics/*` (role-scoped DB-derived KPIs & chart series) |
| `adminService.ts` | `/api/v1/admin/*` (users, verification, audit logs, system settings) |

## 5. Backend Architecture
Layered FastAPI architecture:
`Endpoints (api/v1)` → `Dependencies / Permissions (core/permissions.py)` → `Services (services/*)` → `Repositories (repositories/*)` → `SQLAlchemy 2.x Models (models/*)` + `Optimization / Matching Engines (engines/*)` + `Provider Integrations (integrations/*)`.

## 6. Database ER Diagram
```mermaid
erDiagram
    users ||--o{ refresh_tokens : has
    users ||--o| businesses : owns
    users ||--o| transporter_profiles : owns
    users ||--o| driver_profiles : owns
    businesses ||--o{ shipments : creates
    shipments ||--|| cargos : contains
    shipments ||--o{ shipment_status_history : logs
    transporter_profiles ||--o{ vehicles : owns
    transporter_profiles ||--o{ driver_profiles : employs
    pooling_proposals ||--o{ pooling_proposal_shipments : groups
    shipments ||--o{ pooling_proposal_shipments : included_in
    pooling_proposals ||--o{ pooling_approvals : collects
    pooling_proposals ||--o| route_plans : generates
    route_plans ||--o{ route_stops : orders
    pooling_proposals ||--o| bookings : confirms
    bookings ||--o{ booking_assignments : dispatches
    vehicles ||--o{ booking_assignments : assigned_to
    driver_profiles ||--o{ booking_assignments : driven_by
    shipments ||--o{ tracking_events : records
    route_stops ||--o{ delivery_proofs : verifies
    pooling_proposals ||--o{ cost_allocations : splits
    users ||--o{ notifications : receives
    users ||--o{ complaints : files
    users ||--o{ audit_logs : performs
```

## 7. Database Table Specifications (Core Normalized Tables)
- **Auth & Accounts:** `users` (UUID PK, email/phone unique, `password_hash` Argon2id, `role`, `is_active`, `verification_status`, UTC timestamps), `refresh_tokens` (token_hash, `revoked_at`, `expires_at`), `password_reset_tokens`.
- **Profiles & Fleet:** `businesses` (owner_user_id FK, name, gst_number, category, `location GEOGRAPHY(Point, 4326)`, address fields), `transporter_profiles`, `driver_profiles` (transporter_id FK, license_number), `vehicles` (transporter_id FK, registration_number unique, max_weight_kg, max_volume_m3, deck dimensions, is_covered, status, `current_location GEOGRAPHY(Point, 4326)`).
- **Logistics & Pooling:** `shipments` (business_id FK, reference_code unique, pickup/drop address + `GEOGRAPHY(Point, 4326)`, pickup/delivery windows, estimated_solo_cost_inr, status), `cargos` (shipment_id FK unique, weight_kg, volume_m3, package_count, stackable, requires_covered_body), `shipment_status_history`, `pooling_proposals` (code, vehicle_id FK, status, version, expires_at, total_weight_kg, estimated_total_cost_inr), `pooling_proposal_shipments`, `pooling_approvals` (proposal_id, actor_user_id, actor_role, decision).
- **Routing, Bookings & Tracking:** `route_plans` (proposal_id FK, optimization_status, distance_source `routing_provider | haversine_estimate`, total_distance_km, estimated_duration_min), `route_stops` (route_plan_id FK, sequence_order, stop_type, shipment_id FK, `location GEOGRAPHY(Point, 4326)`, arrival/departure, service_minutes), `bookings` (proposal_id FK, status), `booking_assignments` (booking_id, vehicle_id, driver_id, scheduled_date, status + exclusion/uniqueness checks preventing double-booking), `cost_allocations`, `tracking_events`, `delivery_proofs` (stop_id, method `otp|photo|signature`, file_key, otp_verified, recipient_name), `notifications`, `complaints`, `audit_logs`, `system_settings`.

## 8. API Endpoint Plan (`/api/v1`)
- `GET /health` (DB + PostGIS check)
- `/auth`: `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `GET /me`, `POST /change-password`, `POST /forgot-password`, `POST /reset-password`
- `/businesses`: `GET/PUT /me`, `/transporters`: `GET/PUT /me`, `/drivers`: `GET/PUT /me`
- `/vehicles`: `GET`, `POST`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`
- `/shipments`: `GET`, `POST`, `GET /{id}`, `PATCH /{id}`, `POST /{id}/cancel`, `GET /{id}/history`
- `/compatibility`: `GET /shipments/{id}/matches`
- `/pooling`: `GET`, `POST`, `GET /{id}`, `POST /{id}/approve`, `POST /{id}/reject`
- `/routes`: `POST /optimize`, `GET /{id}`, `PATCH /{id}/stops/reorder`, `PATCH /{id}/stops/{stop_id}`
- `/bookings`: `GET`, `POST /from-proposal/{proposal_id}`, `GET /{id}`, `PATCH /{id}/assign`, `POST /{id}/cancel`
- `/driver/trips`: `GET`, `GET /{id}`, `POST /{id}/start`, `POST /{id}/stops/{stop_id}/arrive`, `POST /{id}/stops/{stop_id}/confirm`, `POST /{id}/stops/{stop_id}/issue`
- `/tracking`: `GET /shipments/{id}`, `POST /events`
- `/notifications`: `GET`, `POST /{id}/read`
- `/analytics`: `GET /business`, `GET /transporter`, `GET /admin`
- `/admin`: `GET /users`, `POST /users/{id}/verify`, `GET /complaints`, `PATCH /complaints/{id}`, `GET /audit-logs`, `GET/PUT /settings`

## 9. Role-Permission Matrix
- **Business:** Own `businesses`, own `shipments`, compatible matches for own shipments, `pooling_proposals` involving own shipments, own `bookings`, own `tracking`, own `notifications`.
- **Transporter:** Own `transporter_profiles`, own `vehicles`, own `drivers`, eligible open `pooling_proposals`, assigned `bookings` & `route_plans`, own `earnings`.
- **Driver:** Only `booking_assignments` / `trips` assigned to `driver_profile.id`, stop confirmations & POD uploads on those trips only.
- **Admin:** Cross-tenant read + verification/moderation/settings/audit-log writes (all admin mutations logged to `audit_logs`).

## 10. Authentication & Security Plan
- **JWT:** Short-lived access token (15–30 min, HS256/RS256 via env secret) + opaque/JWT refresh token stored hashed in `refresh_tokens` with rotation & revocation on logout.
- **Password Hashing:** Argon2id (`pwdlib[argon2]`).
- **IDOR Prevention:** Repository queries scope by `owner_id` / `business_id` / `transporter_id` / `driver_id` from the verified JWT subject, never trusting client-supplied tenant IDs.
- **Upload Security:** Extension + MIME + size validation for KYC docs and POD photos.

## 11. Optimization Engine Design (Google OR-Tools)
- Uses `ortools.constraint_solver.pywrapcp` (CVRPTW + Pickup-and-Delivery precedence `AddPickupAndDelivery`).
- Enforces weight (`max_weight_kg`), volume (`max_volume_m3`), vehicle availability, stop service minutes, and time windows.
- Returns explicit solver status (`OPTIMAL`, `FEASIBLE`, `NO_SOLUTION`, `TIMEOUT`) and `distance_source` so infeasible inputs never fabricate a route.

## 12. Cost Allocation Design
- Configurable strategies: `weight_based`, `volume_based`, `distance_contribution`, and `weight_distance_hybrid` (default).
- Computes solo baseline per shipment vs. shared charter cost, enforcing sum-of-allocations == total pooled cost and returning full formula metadata + `is_estimate: true`.

## 13. Routing Integration Strategy
- `RoutingProvider` interface (`integrations/routing/base.py`) with:
  1. `OSRMProvider` / `OpenRouteServiceProvider` for real road distance & duration matrices.
  2. `HaversineFallbackProvider` explicitly tagged `distance_source = "geographical_approximation"` when no external routing server is configured.

## 14. Frontend Integration Strategy
- Update `apiClient.ts` with `fetch` wrapper, `Authorization: Bearer <token>`, automatic `/auth/refresh` retry on `401`, and standardized `ApiError` handling.
- Update `useAuthStore` to hold real JWT session + keep mock mode gated behind `VITE_USE_MOCK_AUTH=true` in dev.
- Swap each `src/services/*` module incrementally per phase without altering UI components or Tailwind styles.

## 15. Backend Folder Structure
```text
backend/
├── app/
│   ├── main.py
│   ├── core/ (config.py, security.py, permissions.py, exceptions.py)
│   ├── db/ (session.py, base.py)
│   ├── models/
│   ├── schemas/
│   ├── api/v1/ (router.py, endpoints/)
│   ├── services/
│   ├── repositories/
│   ├── engines/ (compatibility/, pooling/, optimization/, cost_allocation/)
│   ├── integrations/ (routing/, storage/)
│   └── utils/
├── migrations/
├── tests/
├── pyproject.toml
├── .env.example
├── docker-compose.yml
└── README.md
```

## 16. Dependency Compatibility Report (Verified on PyPI for Python 3.14.0 ARM64)
All required packages have published compatible wheels for this host (`Python 3.14.0`, `arm64`):
- `fastapi==0.165.0`, `pydantic==2.14.4`, `sqlalchemy==2.1.9`, `geoalchemy2==0.21.0`, `alembic==1.20.1`
- `ortools==9.15.6755`, `psycopg[binary]==3.3.9` / `asyncpg==0.32.0`
- `pwdlib[argon2]==0.4.2` (`argon2-cffi==25.1.0`), `pyjwt==2.15.1`
- `pytest==9.2.0`, `httpx==0.29.0`, `ruff==0.17.6`, `mypy==2.4.1`

## 17. Development Phases & 18. Roadmap
Phases 1 → 10 matching Section 14 of the Backend Master Prompt:
1. Foundation (Scaffold, PostGIS DB, Alembic, Health, CORS)
2. Auth & Role Profiles
3. Vehicles & Shipments CRUD + Ownership
4. Compatibility & Pooling Engine
5. OR-Tools Route Optimization & Cost Allocation
6. Bookings & Concurrency-Safe Assignments
7. Driver Trips, Tracking & POD
8. Notifications & DB-Derived Analytics
9. Progressive Frontend Integration
10. Security Audit, Full-Stack Tests & Deployment

## 19. Potential Technical Risks & Environment Findings
- **Local PostgreSQL + PostGIS & Docker Missing:** Inspection showed `docker` and `psql` are not installed on this Mac (`brew` not found). Backend code & Alembic migrations can be authored and unit-tested, **but** live Postgres/PostGIS integration tests and migrations require either installing Postgres.app / Docker Desktop locally or connecting `DATABASE_URL` to a cloud PostgreSQL+PostGIS database.
- **OR-Tools Matrix Dependency:** OR-Tools requires an external road distance matrix (OSRM/OpenRouteService) for real road distances; without one, fallback Haversine distances must remain explicitly labelled as approximations.
- **CamelCase Contract:** Frontend uses `camelCase` TypeScript types; FastAPI Pydantic schemas must enable `alias_generator=to_camel` so no frontend UI refactoring is needed.

## 20. Recommended Environment Setup
- `python3 -m venv backend/.venv && source backend/.venv/bin/activate`
- Install `postgis/postgis:16-3.4` via Docker Desktop (or Postgres.app with PostGIS) for local Postgres + PostGIS.
- Configure `backend/.env` with `DATABASE_URL`, `JWT_SECRET_KEY`, `CORS_ORIGINS=["http://127.0.0.1:5173"]`, `STORAGE_DIR=./uploads`, and `ROUTING_PROVIDER=haversine_fallback` (or `osrm`).
