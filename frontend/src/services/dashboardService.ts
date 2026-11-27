import {
  MOCK_POOLING_GROUPS,
  MOCK_SHIPMENTS,
  MOCK_VEHICLES,
} from '@/data/mockLogistics';
import type {
  PoolingGroup,
  ServiceResult,
  Shipment,
  UserRole,
  Vehicle,
} from '@/types';
import { simulateMockLatency } from './apiClient';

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
