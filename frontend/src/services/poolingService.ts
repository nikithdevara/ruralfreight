import { mockDatabase } from '@/data/mockDatabase';
import type {
  CostAllocation,
  PaginatedResponse,
  PoolingGroup,
  PoolingGroupStatus,
  ServiceResult,
  Shipment,
  Vehicle,
} from '@/types';
import {
  ApiHttpError,
  apiRequest,
  isFastApiMode,
  simulateMockLatency,
} from './apiClient';
import { shipmentService } from './shipmentService';
import { vehicleService } from './vehicleService';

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
  isSimulatedPreview: boolean;
}

export interface PoolingProposalDetail {
  group: PoolingGroup;
  shipments: Shipment[];
  suggestedVehicle: Vehicle;
  allocations: CostAllocation[];
  businessApproved: boolean;
  transporterAccepted: boolean;
  assumptions: string[];
  isSimulatedPreview: boolean;
  version?: number;
}

export interface BackendCompatibilityMatch {
  shipmentId: string;
  referenceCode: string;
  pickupTown: string;
  dropTown: string;
  cargoCategory: Shipment['cargo']['category'];
  weightKg: number;
  volumeM3: number;
  isFeasible: boolean;
  score: number;
  category: string;
  pickupProximityKm: number | null;
  deliveryProximityKm: number | null;
  distanceSource: string;
  scoringNote: string;
  compatibilityReasons: string[];
  rejectionReasons: string[];
}

interface BackendProposalMember {
  shipmentId: string;
  businessId: string;
  addedInVersion: number;
}

interface BackendProposalApproval {
  id: string;
  proposalVersion: number;
  businessId: string;
  actorUserId: string;
  decision: 'approved' | 'rejected';
  remarks: string | null;
  isValid: boolean;
  createdAt: string;
}

export interface BackendPoolingProposalOut {
  id: string;
  code: string;
  corridorName: string;
  vehicleId: string | null;
  version: number;
  status: string;
  totalWeightKg: number;
  totalVolumeM3: number;
  expiresAt: string;
  shipments: BackendProposalMember[];
  approvals: BackendProposalApproval[];
  createdAt: string;
}

export interface CreatePoolingProposalInput {
  corridorName: string;
  shipmentIds: string[];
  vehicleId?: string | null;
  expiresInHours?: number;
}

let proposalApprovalState: Record<
  string,
  { businessApproved: boolean; transporterAccepted: boolean }
> = {
  'pool-01': { businessApproved: false, transporterAccepted: false },
};

const FALLBACK_VEHICLE: Vehicle = {
  id: 'unassigned',
  transporterId: 'unassigned',
  registrationNumber: 'Unassigned',
  modelName: 'Pending Vehicle Assignment',
  vehicleType: 'pickup_1_5t',
  capacity: {
    maxWeightKg: 1500,
    maxVolumeCubicM: 8,
    deckLengthFt: 8,
    deckWidthFt: 5,
    isCovered: true,
  },
  baseTown: 'Guntur',
  currentCoordinates: { lat: 16.3067, lng: 80.4365 },
  status: 'available',
};

function mapProposalStatus(status: string): PoolingGroupStatus {
  if (status === 'approved') return 'approved';
  if (status === 'booked' || status === 'dispatched') return 'dispatched';
  if (status === 'completed') return 'completed';
  if (status === 'rejected' || status === 'expired') return 'expired';
  if (status === 'draft') return 'forming';
  return 'proposed';
}

interface BackendRouteCostAllocation {
  id: string;
  business_id: string;
  allocation_method: string;
  weight_kg: number;
  volume_m3: number;
  distance_contribution_km: number;
  share_ratio: number;
  allocated_cost_paise: number;
  allocated_cost_inr: number;
  is_estimate: boolean;
  explanation: string;
}

interface BackendRoutePlanSummary {
  id: string;
  total_distance_km: number;
  estimated_total_cost_inr: number;
  allocation_method: string;
  cost_allocations: BackendRouteCostAllocation[];
}

function mapBackendProposalToDetail(
  proposal: BackendPoolingProposalOut,
  shipmentsMap: Map<string, Shipment>,
  vehiclesMap: Map<string, Vehicle>,
  routePlan?: BackendRoutePlanSummary | null,
): PoolingProposalDetail {
  const memberShipments: Shipment[] = proposal.shipments.map((m) => {
    const existing = shipmentsMap.get(m.shipmentId);
    if (existing) return existing;
    return {
      id: m.shipmentId,
      referenceCode: m.shipmentId.slice(0, 8).toUpperCase(),
      businessId: m.businessId,
      businessName: 'Partner Shipper',
      pickupLocation: {
        id: `${m.shipmentId}-p`,
        label: proposal.corridorName,
        addressLine: proposal.corridorName,
        town: proposal.corridorName,
        district: 'Guntur',
        state: 'Andhra Pradesh',
        pincode: '522001',
        coordinates: { lat: 16.3067, lng: 80.4365 },
      },
      dropLocation: {
        id: `${m.shipmentId}-d`,
        label: proposal.corridorName,
        addressLine: proposal.corridorName,
        town: proposal.corridorName,
        district: 'Krishna',
        state: 'Andhra Pradesh',
        pincode: '520001',
        coordinates: { lat: 16.5062, lng: 80.648 },
      },
      cargo: {
        id: `${m.shipmentId}-c`,
        description: 'Pooled Shipment',
        category: 'agri_produce',
        weightKg: Math.round(
          proposal.totalWeightKg / Math.max(1, proposal.shipments.length),
        ),
        volumeCubicM: Number(
          (proposal.totalVolumeM3 / Math.max(1, proposal.shipments.length)).toFixed(2),
        ),
        packageCount: 1,
        packageUnit: 'bags',
        isStackable: true,
        requiresCoveredBody: true,
      },
      pickupWindowStart: proposal.createdAt,
      pickupWindowEnd: proposal.expiresAt,
      deliveryDeadline: proposal.expiresAt,
      estimatedSoloCostInr: 0,
      status: 'proposed',
      createdAt: proposal.createdAt,
    };
  });

  const vehicle =
    (proposal.vehicleId ? vehiclesMap.get(proposal.vehicleId) : undefined) ??
    FALLBACK_VEHICLE;

  const validApprovals = proposal.approvals.filter(
    (a) => a.isValid && a.proposalVersion === proposal.version,
  );
  const businessApproved = validApprovals.some((a) => a.decision === 'approved');
  const utilizationPct =
    vehicle.capacity.maxWeightKg > 0
      ? Math.min(
          100,
          Math.round((proposal.totalWeightKg / vehicle.capacity.maxWeightKg) * 100),
        )
      : 0;

  const allocations: CostAllocation[] = (routePlan?.cost_allocations ?? []).map((ca, idx) => {
    const matchedShipment = memberShipments[idx] ?? memberShipments[0];
    const soloBaselineInr = matchedShipment?.estimatedSoloCostInr ?? 0;
    const allocatedAmountInr = Math.round(ca.allocated_cost_inr);
    return {
      id: ca.id,
      poolingGroupId: proposal.id,
      shipmentId: matchedShipment?.id ?? '',
      businessId: ca.business_id,
      weightSharePct: Math.round(ca.share_ratio * 100),
      distanceSharePct: Math.round(ca.share_ratio * 100),
      allocatedAmountInr,
      soloBaselineInr,
      savingsInr: Math.max(0, soloBaselineInr - allocatedAmountInr),
      calculationBasis:
        ca.allocation_method === 'volume_based'
          ? 'volume_distance_hybrid'
          : 'weight_distance_hybrid',
      isSimulatedPreview: ca.is_estimate,
    };
  });

  const group: PoolingGroup = {
    id: proposal.id,
    code: proposal.code,
    corridorName: proposal.corridorName,
    shipmentIds: proposal.shipments.map((s) => s.shipmentId),
    totalWeightKg: proposal.totalWeightKg,
    totalVolumeCubicM: proposal.totalVolumeM3,
    recommendedVehicleType: vehicle.vehicleType,
    estimatedUtilizationPct: utilizationPct,
    estimatedDistanceKm: routePlan?.total_distance_km ?? 0,
    estimatedTotalCostInr: routePlan?.estimated_total_cost_inr ?? 0,
    status: mapProposalStatus(proposal.status),
    isSimulatedPreview: false,
    createdAt: proposal.createdAt,
  };

  return {
    group,
    shipments: memberShipments,
    suggestedVehicle: vehicle,
    allocations,
    businessApproved,
    transporterAccepted: proposal.status === 'booked',
    assumptions: [
      `Proposal version ${proposal.version} (${proposal.status})`,
      `Valid approvals for current version: ${validApprovals.length}/${proposal.shipments.length}`,
      ...(routePlan
        ? [
            `Route plan (${routePlan.allocation_method}): ${routePlan.total_distance_km.toFixed(1)} km · ₹${routePlan.estimated_total_cost_inr.toLocaleString('en-IN')}`,
          ]
        : ['Optimize route plan to compute shared cost allocations.']),
    ],
    isSimulatedPreview: false,
    version: proposal.version,
  };
}

export const poolingService = {
  async discoverMatches(
    shipmentId: string,
    onlyFeasible = true,
  ): Promise<ServiceResult<BackendCompatibilityMatch[]>> {
    const page = await apiRequest<PaginatedResponse<BackendCompatibilityMatch>>(
      `/compatibility/shipments/${shipmentId}/matches?onlyFeasible=${onlyFeasible}&page=1&pageSize=50`,
    );
    return {
      data: page.items,
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async createProposal(
    input: CreatePoolingProposalInput,
  ): Promise<ServiceResult<BackendPoolingProposalOut>> {
    const created = await apiRequest<BackendPoolingProposalOut>('/pooling', {
      method: 'POST',
      body: {
        corridorName: input.corridorName,
        shipmentIds: input.shipmentIds,
        vehicleId: input.vehicleId ?? null,
        expiresInHours: input.expiresInHours ?? 24,
      },
    });
    return {
      data: created,
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async addShipment(
    proposalId: string,
    shipmentId: string,
  ): Promise<ServiceResult<BackendPoolingProposalOut>> {
    const updated = await apiRequest<BackendPoolingProposalOut>(
      `/pooling/${proposalId}/shipments`,
      {
        method: 'POST',
        body: { shipmentId },
      },
    );
    return {
      data: updated,
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async removeShipment(
    proposalId: string,
    shipmentId: string,
  ): Promise<ServiceResult<BackendPoolingProposalOut>> {
    const updated = await apiRequest<BackendPoolingProposalOut>(
      `/pooling/${proposalId}/shipments/${shipmentId}`,
      {
        method: 'DELETE',
      },
    );
    return {
      data: updated,
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async assignVehicle(
    proposalId: string,
    vehicleId: string,
  ): Promise<ServiceResult<BackendPoolingProposalOut>> {
    const updated = await apiRequest<BackendPoolingProposalOut>(
      `/pooling/${proposalId}/vehicle`,
      {
        method: 'PATCH',
        body: { vehicleId },
      },
    );
    return {
      data: updated,
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async listCompatiblePairs(): Promise<ServiceResult<CompatibleShipmentPair[]>> {
    if (isFastApiMode()) {
      const shipmentsResult = await shipmentService.list();
      const anchor = shipmentsResult.data.find(
        (s) => s.status === 'submitted' || s.status === 'pooling_matched',
      );
      if (!anchor) {
        return {
          data: [],
          source: 'api',
          generatedAt: new Date().toISOString(),
        };
      }

      const matchesResult = await this.discoverMatches(anchor.id, true);
      const pairs: CompatibleShipmentPair[] = matchesResult.data.map((m) => {
        const candidate: Shipment = {
          id: m.shipmentId,
          referenceCode: m.referenceCode,
          businessId: '',
          businessName: `${m.pickupTown} → ${m.dropTown}`,
          pickupLocation: {
            id: `${m.shipmentId}-p`,
            label: m.pickupTown,
            addressLine: m.pickupTown,
            town: m.pickupTown,
            district: m.pickupTown,
            state: 'Andhra Pradesh',
            pincode: '522001',
            coordinates: { lat: 16.3067, lng: 80.4365 },
          },
          dropLocation: {
            id: `${m.shipmentId}-d`,
            label: m.dropTown,
            addressLine: m.dropTown,
            town: m.dropTown,
            district: m.dropTown,
            state: 'Andhra Pradesh',
            pincode: '520001',
            coordinates: { lat: 16.5062, lng: 80.648 },
          },
          cargo: {
            id: `${m.shipmentId}-c`,
            description: `${m.cargoCategory} (${m.weightKg} kg)`,
            category: m.cargoCategory,
            weightKg: m.weightKg,
            volumeCubicM: m.volumeM3,
            packageCount: 1,
            packageUnit: 'bags',
            isStackable: true,
            requiresCoveredBody: true,
          },
          pickupWindowStart: anchor.pickupWindowStart,
          pickupWindowEnd: anchor.pickupWindowEnd,
          deliveryDeadline: anchor.deliveryDeadline,
          estimatedSoloCostInr: 0,
          status: 'submitted',
          createdAt: anchor.createdAt,
        };

        return {
          id: `${anchor.id}:${m.shipmentId}`,
          shipmentA: anchor,
          shipmentB: candidate,
          routeCompatibility: m.score >= 80 ? 'High' : 'Medium',
          timeCompatibility: 'Aligned',
          cargoCompatibility: 'Compatible',
          compatibilityScorePct: m.score,
          estimatedCombinedWeightKg: anchor.cargo.weightKg + m.weightKg,
          estimatedSavingsPct: Math.min(45, Math.max(15, Math.round(m.score * 0.35))),
          poolingGroupId: anchor.id,
          isSimulatedPreview: false,
        };
      });

      return {
        data: pairs,
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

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
    if (isFastApiMode()) {
      const [proposals, shipmentsRes, vehiclesRes] = await Promise.all([
        apiRequest<BackendPoolingProposalOut[]>('/pooling'),
        shipmentService.list().catch(() => ({ data: [] as Shipment[] })),
        vehicleService.list().catch(() => ({ data: [] as Vehicle[] })),
      ]);

      const shipmentsMap = new Map(shipmentsRes.data.map((s) => [s.id, s]));
      const vehiclesMap = new Map(vehiclesRes.data.map((v) => [v.id, v]));

      return {
        data: proposals.map((p) =>
          mapBackendProposalToDetail(p, shipmentsMap, vehiclesMap),
        ),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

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
    if (isFastApiMode()) {
      const [proposal, shipmentsRes, vehiclesRes, routePlan] = await Promise.all([
        apiRequest<BackendPoolingProposalOut>(`/pooling/${id}`),
        shipmentService.list().catch(() => ({ data: [] as Shipment[] })),
        vehicleService.list().catch(() => ({ data: [] as Vehicle[] })),
        apiRequest<BackendRoutePlanSummary>(`/routes/by-proposal/${id}`).catch(() => null),
      ]);
      const shipmentsMap = new Map(shipmentsRes.data.map((s) => [s.id, s]));
      const vehiclesMap = new Map(vehiclesRes.data.map((v) => [v.id, v]));

      return {
        data: mapBackendProposalToDetail(proposal, shipmentsMap, vehiclesMap, routePlan),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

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
    expectedVersion?: number,
  ): Promise<ServiceResult<PoolingProposalDetail | null>> {
    if (isFastApiMode()) {
      if (actor !== 'business') {
        throw new ApiHttpError({
          code: 'ROLE_NOT_ALLOWED',
          message:
            'Transporters accept or reject via Bookings (/bookings/{id}/accept) rather than pooling proposals.',
          statusCode: 403,
        });
      }
      const action = approved ? 'approve' : 'reject';
      await apiRequest<BackendPoolingProposalOut>(`/pooling/${poolId}/${action}`, {
        method: 'POST',
        headers: {
          'Idempotency-Key': `${poolId}-${action}-${Date.now()}`,
        },
        body: {
          expectedVersion: expectedVersion ?? null,
          remarks: approved
            ? 'Approved via RuralFreight portal'
            : 'Rejected via RuralFreight portal',
        },
      });
      return this.getProposalById(poolId);
    }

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
