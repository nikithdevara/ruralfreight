# RuralFreight — Development Roadmap

## Phase 1 (Task 01 — Completed Foundation)
- Vite + React 19 + TypeScript + Tailwind CSS v4 setup
- Design system tokens and base `shadcn/ui` primitives
- Typed domain models (14 core entities) and Andhra Pradesh mock corridor data
- Service boundary + TanStack Query hooks
- Public, Business, Transporter, Driver, and Admin layouts with responsive `AppShell`, `RoleGuard`, and dev-only mock role switcher

## Phase 2 — Business Shipper Workflows
- Install `react-hook-form`, `@hookform/resolvers`, `zod`
- Shipment creation form (cargo dimensions, pickup/drop corridor selection, time windows)
- Shipments table and pooling proposal approval workflow

## Phase 3 — Transporter Fleet & Capacity Workflows
- Install `recharts`
- Fleetora-inspired vehicle capacity cards, cargo bay utilization bars, and driver assignment management
- Pool acceptance and trip earnings views

## Phase 4 — Interactive Mapping & Route Planning
- Install `leaflet`, `react-leaflet`, `@types/leaflet`
- Routerra-inspired split-pane multi-stop route planner and Driver stop execution checklist

## Phase 5 — Admin Analytics & FastAPI Backend Integration
- Python FastAPI + PostgreSQL + PostGIS backend services
- Replace mock service implementations in `src/services/*` with live REST endpoints and JWT authentication
