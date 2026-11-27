import type { GeoPoint } from './business';

export type VehicleType =
  | 'mini_truck_1t'
  | 'pickup_1_5t'
  | 'lcv_3t'
  | 'icv_5t'
  | 'closed_van_2t';

export type VehicleStatus =
  | 'available'
  | 'assigned'
  | 'in_transit'
  | 'maintenance'
  | 'offline';

export interface VehicleCapacity {
  maxWeightKg: number;
  maxVolumeCubicM: number;
  deckLengthFt: number;
  deckWidthFt: number;
  isCovered: boolean;
}

export interface Vehicle {
  id: string;
  transporterId: string;
  registrationNumber: string;
  modelName: string;
  vehicleType: VehicleType;
  capacity: VehicleCapacity;
  baseTown: string;
  currentCoordinates: GeoPoint;
  assignedDriverId?: string;
  status: VehicleStatus;
}

export type DriverStatus = 'available' | 'on_route' | 'resting' | 'inactive';

export interface Driver {
  id: string;
  userId: string;
  transporterId: string;
  fullName: string;
  phone: string;
  licenseNumber: string;
  homeTown: string;
  assignedVehicleId?: string;
  status: DriverStatus;
}
