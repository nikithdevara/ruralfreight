import { mockDatabase } from '@/data/mockDatabase';
import type {
  CostAllocation,
  PoolingGroup,
  ServiceResult,
  Shipment,
  Vehicle,
} from '@/types';
import { simulateMockLatency } from './apiClient';

export interface CompatibleShipmentPair {
  id: string;
  shipmentA: Shipment;
  shipmentB: Shipment;
  routeCompatibility: 'High' | 'Medium';
  timeCompatibility: 'Aligned' | 'Flexible';
  cargoCompatibility: 'Compatible' | 'Requires Covered Body';
  compatibilityScorePct: number;
  estimatedCombinedWeightKg: number;
  estimatedSavingsPct: number;
  poolingGroupId: string;
  isSimulatedPreview: true;
}

export interface PoolingProposalDetail {
  group: PoolingGroup;
  shipments: Shipment[];
  suggestedVehicle: Vehicle;
  allocations: CostAllocation[];
  businessApproved: boolean;
  transporterAccepted: boolean;
  assumptions: string[];
  isSimulatedPreview: true;
}

let proposalApprovalState: Record<
  string,
  { businessApproved: boolean; transporterAccepted: boolean }
> = {
  'pool-01': { businessApproved: false, transporterAccepted: false },
};

export const poolingService = {
  async listCompatiblePairs(): Promise<ServiceResult<CompatibleShipmentPair[]>> {
    const shipments = mockDatabase.shipments;
    const s1 = shipments[0];
    const s2 = shipments[1];
    const s3 = shipments[2];

    const pairs: CompatibleShipmentPair[] = [];
    if (s1 && s2) {
      pairs.push({
        id: 'pair-01',
        shipmentA: s1,
        shipmentB: s2,
        routeCompatibility: 'High',
        timeCompatibility: 'Aligned',
        cargoCompatibility: 'Compatible',
        compatibilityScorePct: 92,
        estimatedCombinedWeightKg: s1.cargo.weightKg + s2.cargo.weightKg,
        estimatedSavingsPct: 34,
        poolingGroupId: 'pool-01',
        isSimulatedPreview: true,
      });
    }
    if (s1 && s3) {
      pairs.push({
        id: 'pair-02',
        shipmentA: s1,
        shipmentB: s3,
        routeCompatibility: 'Medium',
        timeCompatibility: 'Flexible',
        cargoCompatibility: 'Requires Covered Body',
        compatibilityScorePct: 76,
        estimatedCombinedWeightKg: s1.cargo.weightKg + s3.cargo.weightKg,
        estimatedSavingsPct: 24,
        poolingGroupId: 'pool-01',
        isSimulatedPreview: true,
      });
    }

    return simulateMockLatency({
      data: pairs,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async listProposals(): Promise<ServiceResult<PoolingProposalDetail[]>> {
    const details = mockDatabase.poolingGroups.map((group) =>
      buildProposalDetail(group),
    );
    return simulateMockLatency({
      data: details,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getProposalById(
    id: string,
  ): Promise<ServiceResult<PoolingProposalDetail | null>> {
    const group =
      mockDatabase.poolingGroups.find((g) => g.id === id) ??
      mockDatabase.poolingGroups[0] ??
      null;
    return simulateMockLatency({
      data: group ? buildProposalDetail(group) : null,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async approveProposal(
    poolId: string,
    actor: 'business' | 'transporter',
    approved: boolean,
  ): Promise<ServiceResult<PoolingProposalDetail | null>> {
    const current = proposalApprovalState[poolId] ?? {
      businessApproved: false,
      transporterAccepted: false,
    };
    proposalApprovalState[poolId] = {
      ...current,
      ...(actor === 'business'
        ? { businessApproved: approved }
        : { transporterAccepted: approved }),
    };

    mockDatabase.poolingGroups = mockDatabase.poolingGroups.map((g) => {
      if (g.id !== poolId) return g;
      const next = proposalApprovalState[poolId]!;
      const nextStatus =
        !approved
          ? 'expired'
          : next.businessApproved && next.transporterAccepted
            ? 'dispatched'
            : next.businessApproved
              ? 'approved'
              : 'proposed';
      return { ...g, status: nextStatus };
    });

    return this.getProposalById(poolId);
  },
};

function buildProposalDetail(group: PoolingGroup): PoolingProposalDetail {
  const shipments = mockDatabase.shipments.filter((s) =>
    group.shipmentIds.includes(s.id),
  );
  const suggestedVehicle =
    mockDatabase.vehicles.find((v) => v.capacity.maxWeightKg >= group.totalWeightKg) ??
    mockDatabase.vehicles[0]!;

  const totalSolo = shipments.reduce((acc, s) => acc + s.estimatedSoloCostInr, 0);
  const allocations: CostAllocation[] = shipments.map((s) => {
    const weightSharePct = Math.round(
      (s.cargo.weightKg / Math.max(1, group.totalWeightKg)) * 100,
    );
    const allocatedAmountInr = Math.round(
      (group.estimatedTotalCostInr * weightSharePct) / 100,
    );
    return {
      id: `alloc-${s.id}`,
      poolingGroupId: group.id,
      shipmentId: s.id,
      businessId: s.businessId,
      weightSharePct,
      distanceSharePct: Math.round(100 / Math.max(1, shipments.length)),
      allocatedAmountInr,
      soloBaselineInr: s.estimatedSoloCostInr,
      savingsInr: Math.max(0, s.estimatedSoloCostInr - allocatedAmountInr),
      calculationBasis: 'weight_distance_hybrid',
      isSimulatedPreview: true,
    };
  });

  const state = proposalApprovalState[group.id] ?? {
    businessApproved: false,
    transporterAccepted: false,
  };

  return {
    group,
    shipments,
    suggestedVehicle,
    allocations,
    businessApproved: state.businessApproved,
    transporterAccepted: state.transporterAccepted,
    assumptions: [
      `Combined solo baseline (${shipments.length} separate trips): ₹${totalSolo.toLocaleString('en-IN')}`,
      `Shared 1.5T corridor charter estimate: ₹${group.estimatedTotalCostInr.toLocaleString('en-IN')}`,
      'Allocation weighted by payload mass (kg) and corridor segment overlap (illustrative demo model).',
    ],
    isSimulatedPreview: true,
  };
}
