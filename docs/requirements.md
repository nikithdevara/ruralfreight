# RuralFreight — Product Requirements

## 1. Product Vision

RuralFreight connects small-scale businesses in semi-urban and rural areas with transporters who have available vehicle capacity, reducing per-shipment freight costs through collaborative shipment pooling and multi-stop route optimization.

## 2. Core Collaborative Workflow

1. **Business creates shipment** (pickup, drop, cargo weight/volume, time window).
2. **Platform identifies compatible shipments** along shared regional corridors.
3. **Shipments are grouped** into candidate pooling groups.
4. **Vehicle capacity is checked** (weight kg, volume m³, covered/open body constraints).
5. **Multi-stop route is optimized** across pickup and delivery stops.
6. **Shared transportation cost is calculated** transparently against solo baselines.
7. **Business approves** the pooling proposal.
8. **Transporter accepts** the pooled assignment and allocates vehicle + driver.
9. **Driver delivers** along the ordered stop sequence and records completion.

## 3. Primary User Roles

1. **Business Owner / Shipper:** Submits shipments, reviews pooling proposals, approves shared cost allocations, tracks deliveries.
2. **Transporter / Vehicle Owner:** Lists available fleet capacity, reviews corridor pools, assigns vehicles/drivers, tracks utilization and earnings.
3. **Driver / Delivery Personnel:** Executes assigned multi-stop routes, updates stop arrival/completion status, captures delivery proof.
4. **Platform Administrator:** Monitors regional corridors, pooling engine health, user/vehicle verification, and platform rules.

## 4. Task 01 Scope Boundary

Task 01 establishes the frontend foundation only:
- Vite + React 19 + TypeScript + Tailwind CSS v4 setup
- Design tokens and base `shadcn/ui` primitives
- Typed domain models and mock service boundary
- Five role layouts, responsive app shell, role guard, and development-only mock role switcher
- Placeholder dashboards and valid navigation routes

Detailed shipment forms, pooling matching UI, Leaflet maps, and Recharts analytics are out of scope for Task 01.
