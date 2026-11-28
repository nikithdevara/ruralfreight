import { MOCK_LOCATIONS } from '@/data/mockLocations';
import type { Route, RouteStop, ServiceResult } from '@/types';
import { apiRequest, isFastApiMode, simulateMockLatency } from './apiClient';
import { poolingService } from './poolingService';

export interface EditableStopMeta {
  priority: 'earliest' | 'auto' | 'latest';
  parkingSide: 'left' | 'any' | 'right';
}

export interface PlannedRouteState {
  route: Route;
  stopMeta: Record<string, EditableStopMeta>;
}

interface BackendRouteStopResponse {
  id: string;
  vehicle_id: string;
  shipment_id: string;
  stop_sequence: number;
  stop_type: 'pickup' | 'delivery' | 'hub';
  location_name: string;
  lat: number;
  lng: number;
  planned_arrival_min: number;
  planned_departure_min: number;
  service_duration_min: number;
  validation_note: string | null;
}

interface BackendRoutePlanResponse {
  id: string;
  proposal_id: string;
  proposal_version: number;
  optimization_status: string;
  is_valid: boolean;
  total_distance_km: number;
  total_duration_min: number;
  stops: BackendRouteStopResponse[];
}

function formatOffsetTime(minutes: number): string {
  const baseMin = 7 * 60 + Math.max(0, minutes);
  const hrs = Math.floor(baseMin / 60) % 24;
  const mins = baseMin % 60;
  return `${String(hrs).padStart(2, '0')}:${String(mins).padStart(2, '0')}`;
}

function mapRoutePlan(plan: BackendRoutePlanResponse): PlannedRouteState {
  const stops: RouteStop[] = plan.stops.map((s) => ({
    id: s.id,
    routeId: plan.id,
    sequenceOrder: s.stop_sequence,
    stopType: s.stop_type,
    shipmentId: s.shipment_id,
    location: {
      id: `${s.id}-loc`,
      label: s.location_name,
      addressLine: s.location_name,
      town: s.location_name,
      district: 'Guntur',
      state: 'Andhra Pradesh',
      pincode: '522001',
      coordinates: { lat: s.lat, lng: s.lng },
    },
    scheduledArrival: formatOffsetTime(s.planned_arrival_min),
    scheduledDeparture: formatOffsetTime(s.planned_departure_min),
    serviceMinutes: s.service_duration_min,
    distanceFromPreviousKm: 0,
    notes: s.validation_note ?? undefined,
    status: 'pending',
  }));

  const stopMeta: Record<string, EditableStopMeta> = {};
  for (const st of stops) {
    stopMeta[st.id] = { priority: 'auto', parkingSide: 'any' };
  }

  return {
    route: {
      id: plan.id,
      code: `ROUTE-${plan.id.slice(0, 8).toUpperCase()}`,
      poolingGroupId: plan.proposal_id,
      vehicleId: plan.stops[0]?.vehicle_id ?? '',
      driverId: '',
      corridorLabel: stops.map((s) => s.location.town).join(' → ') || 'Optimized Route',
      stops,
      totalDistanceKm: plan.total_distance_km,
      estimatedDurationMinutes: plan.total_duration_min,
      status: plan.is_valid ? 'planned' : 'cancelled',
      isSimulatedPreview: false,
    },
    stopMeta,
  };
}

let activeBackendRoute: PlannedRouteState | null = null;

let activePlannedRoute: PlannedRouteState = {
  route: {
    id: 'pool-01',
    code: 'ROUTE-AP-108',
    poolingGroupId: 'pool-01',
    vehicleId: 'veh-01',
    driverId: 'drv-01',
    corridorLabel: 'Tenali → Guntur → Mangalagiri → Vijayawada',
    totalDistanceKm: 58.4,
    estimatedDurationMinutes: 135,
    status: 'planned',
    isSimulatedPreview: true,
    stops: [
      {
        id: 'rstop-1',
        routeId: 'pool-01',
        sequenceOrder: 1,
        stopType: 'pickup',
        shipmentId: 'shp-102',
        location: MOCK_LOCATIONS.tenaliMarket!,
        scheduledArrival: '07:00',
        scheduledDeparture: '07:20',
        serviceMinutes: 20,
        distanceFromPreviousKm: 0,
        notes: 'GreenHarvest Agro Foods · 11 bags Sona Masoori Rice (550 kg)',
        status: 'pending',
      },
      {
        id: 'rstop-2',
        routeId: 'pool-01',
        sequenceOrder: 2,
        stopType: 'pickup',
        shipmentId: 'shp-101',
        location: MOCK_LOCATIONS.gunturYard!,
        scheduledArrival: '08:10',
        scheduledDeparture: '08:30',
        serviceMinutes: 20,
        distanceFromPreviousKm: 26.2,
        notes: 'Sri Lakshmi Chilli Traders · 14 bags Red Chilli (420 kg)',
        status: 'pending',
      },
      {
        id: 'rstop-3',
        routeId: 'pool-01',
        sequenceOrder: 3,
        stopType: 'delivery',
        shipmentId: 'shp-101',
        location: MOCK_LOCATIONS.mangalagiriTextile!,
        scheduledArrival: '09:05',
        scheduledDeparture: '09:20',
        serviceMinutes: 15,
        distanceFromPreviousKm: 19.4,
        notes: 'Intermediate drop · Handloom & Agro transfer point',
        status: 'pending',
      },
      {
        id: 'rstop-4',
        routeId: 'pool-01',
        sequenceOrder: 4,
        stopType: 'delivery',
        shipmentId: 'shp-102',
        location: MOCK_LOCATIONS.vijayawadaHub!,
        scheduledArrival: '09:55',
        scheduledDeparture: '10:15',
        serviceMinutes: 20,
        distanceFromPreviousKm: 12.8,
        notes: 'RuralMart Wholesale · Final Autonagar hub handoff',
        status: 'pending',
      },
    ],
  },
  stopMeta: {
    'rstop-1': { priority: 'earliest', parkingSide: 'left' },
    'rstop-2': { priority: 'auto', parkingSide: 'any' },
    'rstop-3': { priority: 'auto', parkingSide: 'any' },
    'rstop-4': { priority: 'latest', parkingSide: 'right' },
  },
};

export const routeService = {
  async getRoutePlan(id: string): Promise<ServiceResult<PlannedRouteState>> {
    if (isFastApiMode()) {
      let plan: BackendRoutePlanResponse | null = null;
      const isUuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(
        id,
      );
      if (isUuid) {
        try {
          plan = await apiRequest<BackendRoutePlanResponse>(`/routes/by-proposal/${id}`);
        } catch {
          plan = await apiRequest<BackendRoutePlanResponse>(`/routes/${id}`);
        }
      } else {
        const proposals = await poolingService.listProposals();
        for (const p of proposals.data) {
          try {
            plan = await apiRequest<BackendRoutePlanResponse>(
              `/routes/by-proposal/${p.group.id}`,
            );
            break;
          } catch {
            // Try next proposal
          }
        }
        if (!plan && proposals.data[0]) {
          plan = await apiRequest<BackendRoutePlanResponse>('/routes/optimize', {
            method: 'POST',
            headers: { 'Idempotency-Key': `route-opt-${proposals.data[0].group.id}` },
            body: { proposal_id: proposals.data[0].group.id },
          });
        }
      }

      if (!plan) {
        return {
          data: {
            route: {
              ...activePlannedRoute.route,
              id,
              stops: [],
              corridorLabel: 'No optimized route available',
              totalDistanceKm: 0,
              estimatedDurationMinutes: 0,
              isSimulatedPreview: false,
            },
            stopMeta: {},
          },
          source: 'api',
          generatedAt: new Date().toISOString(),
        };
      }

      activeBackendRoute = mapRoutePlan(plan);
      return {
        data: activeBackendRoute,
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    return simulateMockLatency({
      data: {
        route: {
          ...activePlannedRoute.route,
          stops: [...activePlannedRoute.route.stops],
        },
        stopMeta: { ...activePlannedRoute.stopMeta },
      },
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async updateStop(
    stopId: string,
    patch: Partial<RouteStop> & { meta?: EditableStopMeta },
  ): Promise<ServiceResult<PlannedRouteState>> {
    if (isFastApiMode() && activeBackendRoute) {
      if (patch.serviceMinutes !== undefined) {
        const updated = await apiRequest<BackendRoutePlanResponse>(
          `/routes/${activeBackendRoute.route.id}/stops/${stopId}`,
          {
            method: 'PATCH',
            body: { service_duration_min: patch.serviceMinutes },
          },
        );
        activeBackendRoute = mapRoutePlan(updated);
      }
      return {
        data: activeBackendRoute,
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    const nextStops = activePlannedRoute.route.stops.map((s) =>
      s.id === stopId ? { ...s, ...patch } : s,
    );
    const nextMeta = { ...activePlannedRoute.stopMeta };
    if (patch.meta) {
      nextMeta[stopId] = patch.meta;
    }
    activePlannedRoute = {
      route: { ...activePlannedRoute.route, stops: nextStops },
      stopMeta: nextMeta,
    };
    return this.getRoutePlan(activePlannedRoute.route.id);
  },

  async reorderStops(
    fromIndex: number,
    toIndex: number,
  ): Promise<ServiceResult<PlannedRouteState>> {
    if (isFastApiMode() && activeBackendRoute) {
      const stops = [...activeBackendRoute.route.stops];
      if (
        fromIndex >= 0 &&
        toIndex >= 0 &&
        fromIndex < stops.length &&
        toIndex < stops.length
      ) {
        const [moved] = stops.splice(fromIndex, 1);
        if (moved) stops.splice(toIndex, 0, moved);
        const updated = await apiRequest<BackendRoutePlanResponse>(
          `/routes/${activeBackendRoute.route.id}/stops/reorder`,
          {
            method: 'PATCH',
            body: { stop_ids: stops.map((s) => s.id) },
          },
        );
        activeBackendRoute = mapRoutePlan(updated);
      }
      return {
        data: activeBackendRoute,
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    const stops = [...activePlannedRoute.route.stops];
    if (
      fromIndex < 0 ||
      toIndex < 0 ||
      fromIndex >= stops.length ||
      toIndex >= stops.length
    ) {
      return this.getRoutePlan(activePlannedRoute.route.id);
    }
    const [moved] = stops.splice(fromIndex, 1);
    if (moved) {
      stops.splice(toIndex, 0, moved);
    }
    const reindexed = stops.map((s, idx) => ({ ...s, sequenceOrder: idx + 1 }));
    activePlannedRoute = {
      ...activePlannedRoute,
      route: { ...activePlannedRoute.route, stops: reindexed },
    };
    return this.getRoutePlan(activePlannedRoute.route.id);
  },

  async simulateOptimize(): Promise<ServiceResult<PlannedRouteState>> {
    if (isFastApiMode() && activeBackendRoute) {
      const optimized = await apiRequest<BackendRoutePlanResponse>('/routes/optimize', {
        method: 'POST',
        headers: {
          'Idempotency-Key': `route-reopt-${activeBackendRoute.route.poolingGroupId}-${Date.now()}`,
        },
        body: { proposal_id: activeBackendRoute.route.poolingGroupId },
      });
      activeBackendRoute = mapRoutePlan(optimized);
      return {
        data: activeBackendRoute,
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    const sorted = [...activePlannedRoute.route.stops].sort((a, b) => {
      if (a.stopType === b.stopType) return a.sequenceOrder - b.sequenceOrder;
      return a.stopType === 'pickup' ? -1 : 1;
    });
    const reindexed = sorted.map((s, idx) => ({ ...s, sequenceOrder: idx + 1 }));
    activePlannedRoute = {
      ...activePlannedRoute,
      route: {
        ...activePlannedRoute.route,
        stops: reindexed,
        totalDistanceKm: Number(
          (activePlannedRoute.route.totalDistanceKm * 0.94).toFixed(1),
        ),
        estimatedDurationMinutes: Math.max(
          90,
          activePlannedRoute.route.estimatedDurationMinutes - 12,
        ),
      },
    };
    return this.getRoutePlan(activePlannedRoute.route.id);
  },
};
