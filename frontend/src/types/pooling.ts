export type PoolingGroupStatus =
  | 'forming'
  | 'proposed'
  | 'approved'
  | 'dispatched'
  | 'completed'
  | 'expired';

export interface PoolingGroup {
  id: string;
  code: string;
  corridorName: string;
  shipmentIds: string[];
  totalWeightKg: number;
  totalVolumeCubicM: number;
  recommendedVehicleType: string;
  estimatedUtilizationPct: number;
  estimatedDistanceKm: number;
  estimatedTotalCostInr: number;
  status: PoolingGroupStatus;
  isSimulatedPreview: boolean;
  createdAt: string;
}

export type ProposalStatus =
  | 'pending_business_approval'
  | 'pending_transporter_acceptance'
  | 'accepted'
  | 'rejected'
  | 'expired';

export interface PoolingProposal {
  id: string;
  poolingGroupId: string;
  shipmentId: string;
  businessId: string;
  transporterId?: string;
  proposedVehicleId?: string;
  allocatedCostInr: number;
  soloBaselineCostInr: number;
  estimatedSavingsPct: number;
  expiresAt: string;
  status: ProposalStatus;
  isSimulatedPreview: boolean;
}
