import type { LocationAddress } from './business';

export type CargoCategory =
  | 'agri_produce'
  | 'packaged_goods'
  | 'textile_bales'
  | 'farm_inputs'
  | 'perishable';

export interface Cargo {
  id: string;
  description: string;
  category: CargoCategory;
  weightKg: number;
  volumeCubicM: number;
  packageCount: number;
  packageUnit: 'bags' | 'crates' | 'cartons' | 'bales' | 'pallets';
  isStackable: boolean;
  requiresCoveredBody: boolean;
}

export type ShipmentStatus =
  | 'draft'
  | 'submitted'
  | 'pooling_matched'
  | 'proposed'
  | 'approved'
  | 'assigned'
  | 'in_transit'
  | 'delivered'
  | 'returned'
  | 'cancelled';

export interface Shipment {
  id: string;
  referenceCode: string;
  businessId: string;
  businessName: string;
  pickupLocation: LocationAddress;
  dropLocation: LocationAddress;
  cargo: Cargo;
  pickupWindowStart: string;
  pickupWindowEnd: string;
  deliveryDeadline: string;
  estimatedSoloCostInr: number;
  status: ShipmentStatus;
  poolingGroupId?: string;
  createdAt: string;
}
