import type { LocationAddress } from './business';

export type StopType = 'pickup' | 'delivery' | 'hub';

export type StopStatus = 'pending' | 'arrived' | 'completed' | 'skipped';

export interface RouteStop {
  id: string;
  routeId: string;
  sequenceOrder: number;
  stopType: StopType;
  shipmentId?: string;
  location: LocationAddress;
  scheduledArrival: string;
  scheduledDeparture: string;
  serviceMinutes: number;
  distanceFromPreviousKm: number;
  notes?: string;
  status: StopStatus;
}

export type RouteStatus = 'planned' | 'active' | 'completed' | 'cancelled';

export interface Route {
  id: string;
  code: string;
  poolingGroupId: string;
  vehicleId: string;
  driverId: string;
  corridorLabel: string;
  stops: RouteStop[];
  totalDistanceKm: number;
  estimatedDurationMinutes: number;
  status: RouteStatus;
  isSimulatedPreview: boolean;
}

export type BookingStatus =
  | 'pending_transporter_acceptance'
  | 'accepted'
  | 'rejected'
  | 'assigned'
  | 'interrupted'
  | 'confirmed'
  | 'in_progress'
  | 'completed'
  | 'cancelled';

export interface Booking {
  id: string;
  bookingCode?: string;
  poolingGroupId: string;
  proposalVersion?: number;
  shipmentId: string;
  businessId: string;
  transporterId: string;
  routeId: string;
  agreedAmountInr: number;
  status: BookingStatus;
  createdAt: string;
}

export type AssignmentStatus =
  | 'assigned'
  | 'accepted'
  | 'en_route'
  | 'completed'
  | 'reassigned';

export interface Assignment {
  id: string;
  routeId: string;
  vehicleId: string;
  driverId: string;
  transporterId: string;
  scheduledDate: string;
  status: AssignmentStatus;
  assignedAt: string;
}

export interface CostAllocation {
  id: string;
  poolingGroupId: string;
  shipmentId: string;
  businessId: string;
  weightSharePct: number;
  distanceSharePct: number;
  allocatedAmountInr: number;
  soloBaselineInr: number;
  savingsInr: number;
  calculationBasis: 'weight_distance_hybrid' | 'volume_distance_hybrid';
  isSimulatedPreview: boolean;
}
