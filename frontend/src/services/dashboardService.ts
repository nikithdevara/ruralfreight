import {
  MOCK_POOLING_GROUPS,
  MOCK_SHIPMENTS,
  MOCK_VEHICLES,
} from '@/data/mockLogistics';
import type {
  Booking,
  PoolingGroup,
  ServiceResult,
  Shipment,
  UserRole,
  Vehicle,
} from '@/types';
import { isFastApiMode, simulateMockLatency } from './apiClient';
import { operationsService } from './operationsService';
import { poolingService } from './poolingService';
import { shipmentService } from './shipmentService';
import { vehicleService } from './vehicleService';

export interface DashboardKpi {
  id: string;
  label: string;
  value: string;
  helperText: string;
  tone: 'neutral' | 'primary' | 'success' | 'warning';
}

export interface SampleRouteStopPreview {
  seq: number;
  type: 'Pickup' | 'Delivery';
  town: string;
  window: string;
}

export interface CostComparisonPoint {
  corridor: string;
  soloInr: number;
  pooledInr: number;
}

export interface UtilizationPoint {
  vehicle: string;
  usedPct: number;
}

export interface RoleDashboardSummary {
  role: UserRole;
  kpis: DashboardKpi[];
  sampleShipments: Shipment[];
  sampleVehicles: Vehicle[];
  samplePools: PoolingGroup[];
  sampleStops: SampleRouteStopPreview[];
  costSeries: CostComparisonPoint[];
  utilizationSeries: UtilizationPoint[];
  disclaimer: string;
}

const SAMPLE_DRIVER_STOPS: SampleRouteStopPreview[] = [
  { seq: 1, type: 'Pickup', town: 'Tenali Rice & Grain Mandi', window: '07:00 AM' },
  { seq: 2, type: 'Pickup', town: 'Guntur Mirchi Yard', window: '08:15 AM' },
  { seq: 3, type: 'Delivery', town: 'Vijayawada Autonagar Hub', window: '10:30 AM' },
];

const SAMPLE_COST_SERIES: CostComparisonPoint[] = [
  { corridor: 'GNT–VJA', soloInr: 1850, pooledInr: 1180 },
  { corridor: 'TNL–VJA', soloInr: 2100, pooledInr: 1400 },
  { corridor: 'MGL–NRT', soloInr: 2450, pooledInr: 1620 },
];

const SAMPLE_UTILIZATION_SERIES: UtilizationPoint[] = [
  { vehicle: 'AP-07-TX-4821', usedPct: 86 },
  { vehicle: 'AP-16-BY-9034', usedPct: 62 },
  { vehicle: 'AP-07-CM-2219', usedPct: 78 },
];

const ROLE_KPIS: Record<UserRole, DashboardKpi[]> = {
  business: [
    {
      id: 'biz-total',
      label: 'Total Shipments (Demo)',
      value: '14',
      helperText: '3 active in current corridor',
      tone: 'primary',
    },
    {
      id: 'biz-pending',
      label: 'Pending Proposals',
      value: '2',
      helperText: 'Awaiting shipper review (Mock)',
      tone: 'warning',
    },
    {
      id: 'biz-completed',
      label: 'Completed Deliveries',
      value: '11',
      helperText: 'Last 30 days (Illustrative)',
      tone: 'neutral',
    },
    {
      id: 'biz-savings',
      label: 'Est. Cost Savings (Demo)',
      value: '₹6,420',
      helperText: 'Simulated solo vs. pooled baseline',
      tone: 'success',
    },
  ],
  transporter: [
    {
      id: 'trn-fleet',
      label: 'Total Fleet Units',
      value: '3',
      helperText: '1 available · 1 assigned · 1 in transit',
      tone: 'primary',
    },
    {
      id: 'trn-pools',
      label: 'Open Load Proposals',
      value: '2',
      helperText: 'Tenali–Guntur–Vijayawada (Mock)',
      tone: 'warning',
    },
    {
      id: 'trn-util',
      label: 'Avg. Capacity Fit (Demo)',
      value: '75%',
      helperText: 'Sample payload utilization',
      tone: 'success',
    },
    {
      id: 'trn-earnings',
      label: 'Est. Monthly Payouts',
      value: '₹48,500',
      helperText: 'Illustrative demo earnings',
      tone: 'neutral',
    },
  ],
  driver: [
    {
      id: 'drv-trips',
      label: "Today's Trips",
      value: '1',
      helperText: 'POOL-AP-108 · 3 ordered stops',
      tone: 'primary',
    },
    {
      id: 'drv-dist',
      label: 'Route Distance (Demo)',
      value: '58.4 km',
      helperText: 'Tenali → Guntur → Vijayawada',
      tone: 'neutral',
    },
    {
      id: 'drv-load',
      label: 'Assigned Load',
      value: '970 kg',
      helperText: 'Within 1,000 kg mock limit',
      tone: 'success',
    },
    {
      id: 'drv-window',
      label: 'Next Pickup',
      value: '07:00 AM',
      helperText: 'Tenali Rice & Grain Mandi',
      tone: 'warning',
    },
  ],
  admin: [
    {
      id: 'adm-users',
      label: 'Businesses & Fleets',
      value: '28',
      helperText: '18 businesses · 10 transporters (Demo)',
      tone: 'primary',
    },
    {
      id: 'adm-shipments',
      label: 'Active Shipments',
      value: '19',
      helperText: 'Across 4 AP corridors (Mock)',
      tone: 'neutral',
    },
    {
      id: 'adm-util',
      label: 'Avg. Vehicle Utilization',
      value: '78%',
      helperText: 'Illustrative platform benchmark',
      tone: 'success',
    },
    {
      id: 'adm-savings',
      label: 'Est. Platform Savings',
      value: '₹34,800',
      helperText: 'Mock demo figure only',
      tone: 'warning',
    },
  ],
};

export const dashboardService = {
  async getRoleDashboard(role: UserRole): Promise<ServiceResult<RoleDashboardSummary>> {
    if (isFastApiMode()) {
      const canReadShipments = role === 'business' || role === 'admin';
      const canReadVehicles = role === 'transporter' || role === 'admin';
      const canReadPooling =
        role === 'business' || role === 'transporter' || role === 'admin';

      const [shipmentsRes, vehiclesRes, proposalsRes, bookingsRes] = await Promise.all([
        canReadShipments
          ? shipmentService.list().catch(() => ({ data: [] as Shipment[] }))
          : Promise.resolve({ data: [] as Shipment[] }),
        canReadVehicles
          ? vehicleService.list().catch(() => ({ data: [] as Vehicle[] }))
          : Promise.resolve({ data: [] as Vehicle[] }),
        canReadPooling
          ? poolingService.listProposals().catch(() => ({ data: [] }))
          : Promise.resolve({ data: [] }),
        operationsService.listBookings().catch(() => ({ data: [] as Booking[] })),
      ]);

      const shipments = shipmentsRes.data;
      const vehicles = vehiclesRes.data;
      const pools: PoolingGroup[] = proposalsRes.data.map((p) => p.group);
      const bookings = bookingsRes.data;

      let kpis: DashboardKpi[] = [];
      if (role === 'business') {
        const activeCount = shipments.filter(
          (s) => s.status !== 'cancelled' && s.status !== 'delivered',
        ).length;
        const pendingProposals = pools.filter((p) => p.status === 'proposed').length;
        const deliveredCount = shipments.filter((s) => s.status === 'delivered').length;
        kpis = [
          {
            id: 'biz-total',
            label: 'Total Shipments',
            value: String(shipments.length),
            helperText: `${activeCount} active in backend`,
            tone: 'primary',
          },
          {
            id: 'biz-pending',
            label: 'Pending Proposals',
            value: String(pendingProposals),
            helperText: 'Awaiting shipper review',
            tone: 'warning',
          },
          {
            id: 'biz-completed',
            label: 'Completed Deliveries',
            value: String(deliveredCount),
            helperText: 'Delivered shipments',
            tone: 'neutral',
          },
          {
            id: 'biz-savings',
            label: 'Est. Cost Savings',
            value: 'Unavailable',
            helperText: 'Analytics summary endpoint not yet implemented',
            tone: 'success',
          },
        ];
      } else if (role === 'transporter') {
        const availCount = vehicles.filter((v) => v.status === 'available').length;
        const assignedCount = vehicles.filter((v) => v.status === 'assigned').length;
        const openProposals = pools.filter(
          (p) => p.status === 'proposed' || p.status === 'approved',
        ).length;
        const avgUtil =
          vehicles.length > 0
            ? `${Math.round(
                pools.reduce((acc, p) => acc + p.estimatedUtilizationPct, 0) /
                  Math.max(1, pools.length),
              )}%`
            : '0%';
        kpis = [
          {
            id: 'trn-fleet',
            label: 'Total Fleet Units',
            value: String(vehicles.length),
            helperText: `${availCount} available · ${assignedCount} assigned`,
            tone: 'primary',
          },
          {
            id: 'trn-pools',
            label: 'Open Load Proposals',
            value: String(openProposals),
            helperText: `${bookings.length} total bookings`,
            tone: 'warning',
          },
          {
            id: 'trn-util',
            label: 'Avg. Capacity Fit',
            value: pools.length > 0 ? avgUtil : 'Unavailable',
            helperText: pools.length > 0 ? 'From active proposals' : 'No active proposals',
            tone: 'success',
          },
          {
            id: 'trn-earnings',
            label: 'Monthly Payouts',
            value: 'Unavailable',
            helperText: 'Earnings analytics endpoint not yet implemented',
            tone: 'neutral',
          },
        ];
      } else if (role === 'driver') {
        const activeBookings = bookings.filter(
          (b) => b.status === 'assigned' || b.status === 'accepted',
        ).length;
        kpis = [
          {
            id: 'drv-trips',
            label: 'Assigned Bookings',
            value: String(activeBookings),
            helperText: `${bookings.length} total driver-visible bookings`,
            tone: 'primary',
          },
          {
            id: 'drv-dist',
            label: 'Route Distance',
            value: 'Unavailable',
            helperText: 'Trip telemetry endpoint in Checkpoint 3+',
            tone: 'neutral',
          },
          {
            id: 'drv-load',
            label: 'Assigned Load',
            value: 'Unavailable',
            helperText: 'Select a trip to view stop details',
            tone: 'success',
          },
          {
            id: 'drv-window',
            label: 'Next Pickup',
            value: 'Unavailable',
            helperText: 'Pending trip dispatch',
            tone: 'warning',
          },
        ];
      } else {
        const activeShipments = shipments.filter(
          (s) => s.status !== 'cancelled' && s.status !== 'delivered',
        ).length;
        kpis = [
          {
            id: 'adm-users',
            label: 'Registered Vehicles',
            value: String(vehicles.length),
            helperText: `${bookings.length} bookings recorded`,
            tone: 'primary',
          },
          {
            id: 'adm-shipments',
            label: 'Active Shipments',
            value: String(activeShipments),
            helperText: `${shipments.length} total shipments`,
            tone: 'neutral',
          },
          {
            id: 'adm-util',
            label: 'Pooling Proposals',
            value: String(pools.length),
            helperText: 'Across active corridors',
            tone: 'success',
          },
          {
            id: 'adm-savings',
            label: 'Platform Savings',
            value: 'Unavailable',
            helperText: 'Platform analytics endpoint not yet implemented',
            tone: 'warning',
          },
        ];
      }

      const utilizationSeries: UtilizationPoint[] = vehicles.slice(0, 5).map((v) => ({
        vehicle: v.registrationNumber,
        usedPct: v.status === 'available' ? 0 : 100,
      }));

      return {
        source: 'api',
        generatedAt: new Date().toISOString(),
        data: {
          role,
          kpis,
          sampleShipments: shipments,
          sampleVehicles: vehicles,
          samplePools: pools,
          sampleStops: [],
          costSeries: [],
          utilizationSeries,
          disclaimer:
            'Live Backend Data: KPIs reflect PostgreSQL records. Metrics marked Unavailable do not yet have a dedicated backend analytics endpoint.',
        },
      };
    }

    const payload: ServiceResult<RoleDashboardSummary> = {
      source: 'mock',
      generatedAt: new Date().toISOString(),
      data: {
        role,
        kpis: ROLE_KPIS[role],
        sampleShipments: MOCK_SHIPMENTS,
        sampleVehicles: MOCK_VEHICLES,
        samplePools: MOCK_POOLING_GROUPS,
        sampleStops: SAMPLE_DRIVER_STOPS,
        costSeries: SAMPLE_COST_SERIES,
        utilizationSeries: SAMPLE_UTILIZATION_SERIES,
        disclaimer:
          'Demo Data Notice: Metrics, compatibility scores, route distances, and cost savings are static illustrative placeholders—not live optimization outputs.',
      },
    };

    return simulateMockLatency(payload);
  },
};
