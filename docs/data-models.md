# RuralFreight — Domain Data Models

All domain interfaces are defined in `frontend/src/types/` and re-exported from `src/types/index.ts`.

## Core Entities

1. **`User`** (`auth.ts`): `id`, `fullName`, `email`, `phone`, `role` (`business | transporter | driver | admin`), `organizationName`, `locationLabel`, `avatarInitials`, `isActive`, `createdAt`.
2. **`Business`** (`business.ts`): `id`, `ownerUserId`, `name`, `gstNumber?`, `category`, `primaryAddress` (`LocationAddress` with `GeoPoint { lat, lng }`), `verified`, `createdAt`.
3. **`Shipment`** (`shipment.ts`): `id`, `referenceCode`, `businessId`, `businessName`, `pickupLocation`, `dropLocation`, `cargo`, `pickupWindowStart`, `pickupWindowEnd`, `deliveryDeadline`, `estimatedSoloCostInr`, `status`, `poolingGroupId?`, `createdAt`.
4. **`Cargo`** (`shipment.ts`): `id`, `description`, `category`, `weightKg`, `volumeCubicM`, `packageCount`, `packageUnit`, `isStackable`, `requiresCoveredBody`.
5. **`Vehicle`** (`fleet.ts`): `id`, `transporterId`, `registrationNumber`, `modelName`, `vehicleType`, `capacity` (`maxWeightKg`, `maxVolumeCubicM`, `deckLengthFt`, `deckWidthFt`, `isCovered`), `baseTown`, `currentCoordinates` (`GeoPoint`), `assignedDriverId?`, `status`.
6. **`Driver`** (`fleet.ts`): `id`, `userId`, `transporterId`, `fullName`, `phone`, `licenseNumber`, `homeTown`, `assignedVehicleId?`, `status`.
7. **`PoolingGroup`** (`pooling.ts`): `id`, `code`, `corridorName`, `shipmentIds`, `totalWeightKg`, `totalVolumeCubicM`, `recommendedVehicleType`, `estimatedUtilizationPct`, `estimatedDistanceKm`, `estimatedTotalCostInr`, `status`, `isSimulatedPreview`, `createdAt`.
8. **`PoolingProposal`** (`pooling.ts`): `id`, `poolingGroupId`, `shipmentId`, `businessId`, `transporterId?`, `proposedVehicleId?`, `allocatedCostInr`, `soloBaselineCostInr`, `estimatedSavingsPct`, `expiresAt`, `status`, `isSimulatedPreview`.
9. **`Route`** (`routing.ts`): `id`, `code`, `poolingGroupId`, `vehicleId`, `driverId`, `corridorLabel`, `stops` (`RouteStop[]`), `totalDistanceKm`, `estimatedDurationMinutes`, `status`, `isSimulatedPreview`.
10. **`RouteStop`** (`routing.ts`): `id`, `routeId`, `sequenceOrder`, `stopType` (`pickup | delivery | hub`), `shipmentId?`, `location`, `scheduledArrival`, `scheduledDeparture`, `serviceMinutes`, `distanceFromPreviousKm`, `notes?`, `status`.
11. **`Booking`** (`routing.ts`): `id`, `poolingGroupId`, `shipmentId`, `businessId`, `transporterId`, `routeId`, `agreedAmountInr`, `status`, `createdAt`.
12. **`Assignment`** (`routing.ts`): `id`, `routeId`, `vehicleId`, `driverId`, `transporterId`, `scheduledDate`, `status`, `assignedAt`.
13. **`CostAllocation`** (`routing.ts`): `id`, `poolingGroupId`, `shipmentId`, `businessId`, `weightSharePct`, `distanceSharePct`, `allocatedAmountInr`, `soloBaselineInr`, `savingsInr`, `calculationBasis`, `isSimulatedPreview`.
14. **`Notification`** (`notification.ts`): `id`, `recipientRole`, `title`, `message`, `severity`, `isRead`, `createdAt`, `actionPath?`.

## PostGIS & FastAPI Alignment Notes

- `GeoPoint` (`{ lat, lng }`) maps cleanly to PostGIS `GEOGRAPHY(Point, 4326)` columns via FastAPI Pydantic schemas.
- Timestamps use ISO-8601 UTC strings.
- `isSimulatedPreview` flags on pooling, route, and cost models prevent mock previews from being mistaken for real optimization outputs.
