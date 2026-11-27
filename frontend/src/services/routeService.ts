import { MOCK_LOCATIONS } from '@/data/mockLocations';
import type { Route, RouteStop, ServiceResult } from '@/types';
import { simulateMockLatency } from './apiClient';

export interface EditableStopMeta {
  priority: 'earliest' | 'auto' | 'latest';
  parkingSide: 'left' | 'any' | 'right';
}

export interface PlannedRouteState {
  route: Route;
  stopMeta: Record<string, EditableStopMeta>;
}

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
  async getRoutePlan(_id: string): Promise<ServiceResult<PlannedRouteState>> {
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
        totalDistanceKm: 56.2,
        estimatedDurationMinutes: 128,
      },
    };
    return this.getRoutePlan(activePlannedRoute.route.id);
  },
};
