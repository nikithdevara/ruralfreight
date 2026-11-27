import { mockDatabase } from '@/data/mockDatabase';
import { MOCK_NOTIFICATIONS } from '@/data/mockLogistics';
import type {
  Assignment,
  Booking,
  Notification,
  ServiceResult,
  UserRole,
} from '@/types';
import { simulateMockLatency } from './apiClient';

export interface ComplaintRecord {
  id: string;
  referenceCode: string;
  reportedBy: string;
  role: UserRole;
  category: 'delay' | 'cargo_damage' | 'billing' | 'route_issue';
  summary: string;
  status: 'open' | 'in_review' | 'resolved';
  createdAt: string;
}

export interface EarningsPoint {
  month: string;
  payoutInr: number;
  trips: number;
}

export interface AuditLogEntry {
  id: string;
  actor: string;
  action: string;
  target: string;
  timestamp: string;
}

let bookingsStore: Booking[] = [
  {
    id: 'bkg-01',
    poolingGroupId: 'pool-01',
    shipmentId: 'shp-101',
    businessId: 'biz-01',
    transporterId: 'trn-01',
    routeId: 'pool-01',
    agreedAmountInr: 1180,
    status: 'in_progress',
    createdAt: '2026-11-27T18:00:00Z',
  },
  {
    id: 'bkg-02',
    poolingGroupId: 'pool-01',
    shipmentId: 'shp-102',
    businessId: 'biz-02',
    transporterId: 'trn-01',
    routeId: 'pool-01',
    agreedAmountInr: 1400,
    status: 'confirmed',
    createdAt: '2026-11-27T18:10:00Z',
  },
];

let assignmentsStore: Assignment[] = [
  {
    id: 'asg-01',
    routeId: 'pool-01',
    vehicleId: 'veh-01',
    driverId: 'drv-01',
    transporterId: 'trn-01',
    scheduledDate: '2026-11-28',
    status: 'en_route',
    assignedAt: '2026-11-27T18:30:00Z',
  },
];

let notificationsStore: Notification[] = [...MOCK_NOTIFICATIONS];

let complaintsStore: ComplaintRecord[] = [
  {
    id: 'cmp-01',
    referenceCode: 'CMP-AP-401',
    reportedBy: 'Sri Lakshmi Rice Mill',
    role: 'business',
    category: 'delay',
    summary: 'Morning gate queue at Guntur Mirchi Yard delayed loading by 25 minutes.',
    status: 'in_review',
    createdAt: '2026-11-27T11:20:00Z',
  },
  {
    id: 'cmp-02',
    referenceCode: 'CMP-AP-402',
    reportedBy: 'Krishna Valley Fleet Operators',
    role: 'transporter',
    category: 'billing',
    summary: 'Clarification requested on Tenali–Vijayawada toll reimbursement.',
    status: 'open',
    createdAt: '2026-11-27T15:40:00Z',
  },
];

const earningsSeries: EarningsPoint[] = [
  { month: 'Jul', payoutInr: 31200, trips: 14 },
  { month: 'Aug', payoutInr: 36800, trips: 17 },
  { month: 'Sep', payoutInr: 41500, trips: 19 },
  { month: 'Oct', payoutInr: 44900, trips: 21 },
  { month: 'Nov', payoutInr: 48500, trips: 23 },
];

const auditLogs: AuditLogEntry[] = [
  {
    id: 'aud-01',
    actor: 'Ananya Sharma (Admin)',
    action: 'Verified GST & Fleet Permit',
    target: 'Sri Lakshmi Rice Mill',
    timestamp: '2026-11-27 16:40',
  },
  {
    id: 'aud-02',
    actor: 'Srinivas Rao (Transporter)',
    action: 'Assigned AP-07-TX-4821',
    target: 'POOL-AP-108',
    timestamp: '2026-11-27 18:30',
  },
];

export const operationsService = {
  async listBookings(): Promise<ServiceResult<Booking[]>> {
    return simulateMockLatency({
      data: [...bookingsStore],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async listAssignments(): Promise<ServiceResult<Assignment[]>> {
    return simulateMockLatency({
      data: [...assignmentsStore],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getEarningsSummary(): Promise<ServiceResult<EarningsPoint[]>> {
    return simulateMockLatency({
      data: [...earningsSeries],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async listNotifications(role?: UserRole): Promise<ServiceResult<Notification[]>> {
    const items = role
      ? notificationsStore.filter((n) => n.recipientRole === role)
      : notificationsStore;
    return simulateMockLatency({
      data: [...items],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async markNotificationRead(id: string): Promise<ServiceResult<Notification[]>> {
    notificationsStore = notificationsStore.map((n) =>
      n.id === id ? { ...n, isRead: true } : n,
    );
    return this.listNotifications();
  },

  async listComplaints(): Promise<ServiceResult<ComplaintRecord[]>> {
    return simulateMockLatency({
      data: [...complaintsStore],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async updateComplaintStatus(
    id: string,
    status: ComplaintRecord['status'],
  ): Promise<ServiceResult<ComplaintRecord[]>> {
    complaintsStore = complaintsStore.map((c) =>
      c.id === id ? { ...c, status } : c,
    );
    return this.listComplaints();
  },

  async listAuditLogs(): Promise<ServiceResult<AuditLogEntry[]>> {
    return simulateMockLatency({
      data: [...auditLogs],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getLiveVehicles(): Promise<ServiceResult<typeof mockDatabase.vehicles>> {
    return simulateMockLatency({
      data: [...mockDatabase.vehicles],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },
};
