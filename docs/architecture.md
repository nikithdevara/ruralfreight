# RuralFreight — Frontend Architecture

## 1. Architectural Overview

RuralFreight is structured as a modular, role-scoped React 19 + TypeScript single-page application using Vite and Tailwind CSS v4. The frontend is intentionally decoupled from backend persistence so that mock services in Task 01 can be replaced cleanly by a Python FastAPI + PostgreSQL/PostGIS backend without rewriting UI components.

## 2. Layering & Separation of Concerns

```text
Pages (pages/*)
  └── Hooks (hooks/* · TanStack Query)
        └── Services (services/* · API / Mock boundary)
              └── Domain Types (types/*) & Mock Data (data/*)
```

- **UI Primitives (`src/components/ui/`):** Accessible Radix UI + Tailwind v4 components (`Button`, `Card`, `Badge`, `Sheet`, `DropdownMenu`, `Alert`, `Avatar`, `Separator`).
- **Common Components (`src/components/common/`):** Reusable cross-role UI (`BrandLogo`, `PageHeader`, `StatCard`, `StatusBadge`, `EmptyState`, `ModulePlaceholderPage`).
- **Layouts (`src/layouts/` & `src/components/layout/`):** Five distinct entry layouts (`PublicLayout`, `BusinessLayout`, `TransporterLayout`, `DriverLayout`, `AdminLayout`) sharing a responsive `AppShell` (collapsible desktop sidebar + mobile `Sheet` drawer).
- **Client State (`src/stores/`):** Zustand stores strictly for UI state (`useUiStore`) and development-only mock session state (`useAuthStore`).
- **Server State (`src/hooks/` & `src/services/`):** TanStack Query manages asynchronous data fetching and caching, calling dedicated service modules (`dashboardService`, `notificationService`, `authService`).

## 3. Role-Based Routing & Protection

- `/`, `/login` → `PublicLayout`
- `/business/*` → `RoleGuard(allowedRole="business")` → `BusinessLayout`
- `/transporter/*` → `RoleGuard(allowedRole="transporter")` → `TransporterLayout`
- `/driver/*` → `RoleGuard(allowedRole="driver")` → `DriverLayout`
- `/admin/*` → `RoleGuard(allowedRole="admin")` → `AdminLayout`

All secondary sidebar routes map to `ModulePlaceholderPage` during Task 01 so there are zero dead links or 404s.

## 4. Future FastAPI + PostGIS Integration Strategy

- **Base Client (`src/services/apiClient.ts`):** Holds `VITE_API_BASE_URL` and will host `fetch`/HTTP interceptors, JWT bearer injection, and error normalization (`ApiError`).
- **DTO Translation:** FastAPI/Pydantic `snake_case` payloads will be mapped to frontend `camelCase` domain types inside `src/services/*` (or via Pydantic `alias_generator=to_camel`), keeping UI components untouched.
- **Deferred Libraries:** `recharts`, `leaflet`, `react-leaflet`, `react-hook-form`, and `zod` are deferred until their respective feature tasks to keep the Task 01 bundle minimal.
