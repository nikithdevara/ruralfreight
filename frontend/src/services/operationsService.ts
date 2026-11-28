import { mockDatabase } from '@/data/mockDatabase';
import { MOCK_NOTIFICATIONS } from '@/data/mockLogistics';
import type {
  Assignment,
  AssignmentStatus,
  Booking,
  BookingStatus,
  Notification,
  ServiceResult,
  UserRole,
} from '@/types';
import { apiRequest, isFastApiMode, simulateMockLatency } from './apiClient';
import { mapBackendNotification, notificationService } from './notificationService';
import { vehicleService } from './vehicleService';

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

interface BackendBookingShipmentSnapshot {
  shipment_id: string;
  previous_status: string | null;
  status_at_acceptance: string | null;
  restored_at: string | null;
}

interface BackendVehicleAssignment {
  id: string;
  booking_id: string;
  vehicle_id: string;
  driver_id: string | null;
  assigned_by_user_id: string;
  status: string;
  assigned_at: string;
  released_at: string | null;
  notes: string | null;
}

export interface BackendBookingResponse {
  id: string;
  booking_code: string;
  proposal_id: string | null;
  proposal_version: number;
  route_plan_id: string | null;
  transporter_id: string;
  created_by_user_id: string;
  status: BookingStatus;
  total_pooled_cost_paise: number;
  estimated_total_cost_inr: number;
  accepted_at: string | null;
  rejected_at: string | null;
  rejection_reason: string | null;
  cancelled_at: string | null;
  cancellation_reason: string | null;
  shipment_snapshots: BackendBookingShipmentSnapshot[];
  assignments: BackendVehicleAssignment[];
  created_at: string;
  updated_at: string;
}

function mapBookingResponse(b: BackendBookingResponse): Booking {
  return {
    id: b.id,
    bookingCode: b.booking_code,
    poolingGroupId: b.proposal_id ?? b.booking_code,
    proposalVersion: b.proposal_version,
    shipmentId: b.shipment_snapshots[0]?.shipment_id ?? '',
    businessId: b.created_by_user_id,
    transporterId: b.transporter_id,
    routeId: b.route_plan_id ?? '',
    agreedAmountInr: b.estimated_total_cost_inr,
    status: b.status,
    createdAt: b.created_at,
  };
}

function mapAssignmentStatus(status: string): AssignmentStatus {
  if (status === 'active') return 'assigned';
  if (status === 'completed') return 'completed';
  if (status === 'released') return 'reassigned';
  return 'assigned';
}

function mapAssignmentsFromBookings(bookings: BackendBookingResponse[]): Assignment[] {
  const items: Assignment[] = [];
  for (const b of bookings) {
    for (const a of b.assignments) {
      items.push({
        id: a.id,
        routeId: b.route_plan_id ?? b.booking_code,
        vehicleId: a.vehicle_id,
        driverId: a.driver_id ?? 'unassigned',
        transporterId: b.transporter_id,
        scheduledDate: b.created_at.slice(0, 10),
        status: mapAssignmentStatus(a.status),
        assignedAt: a.assigned_at,
      });
    }
  }
  return items;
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
    if (isFastApiMode()) {
      const items = await apiRequest<BackendBookingResponse[]>('/bookings');
      return {
        data: items.map(mapBookingResponse),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    return simulateMockLatency({
      data: [...bookingsStore],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getBookingById(id: string): Promise<ServiceResult<Booking>> {
    const item = await apiRequest<BackendBookingResponse>(`/bookings/${id}`);
    return {
      data: mapBookingResponse(item),
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async createBooking(input: {
    proposalId: string;
    routePlanId: string;
    transporterId: string;
  }): Promise<ServiceResult<Booking>> {
    const created = await apiRequest<BackendBookingResponse>('/bookings', {
      method: 'POST',
      headers: { 'Idempotency-Key': `bkg-create-${input.proposalId}-${Date.now()}` },
      body: {
        proposal_id: input.proposalId,
        route_plan_id: input.routePlanId,
        transporter_id: input.transporterId,
      },
    });
    return {
      data: mapBookingResponse(created),
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async acceptBooking(bookingId: string): Promise<ServiceResult<Booking>> {
    const updated = await apiRequest<BackendBookingResponse>(
      `/bookings/${bookingId}/accept`,
      {
        method: 'POST',
        headers: { 'Idempotency-Key': `bkg-accept-${bookingId}-${Date.now()}` },
      },
    );
    return {
      data: mapBookingResponse(updated),
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async rejectBooking(
    bookingId: string,
    reason?: string,
  ): Promise<ServiceResult<Booking>> {
    const updated = await apiRequest<BackendBookingResponse>(
      `/bookings/${bookingId}/reject`,
      {
        method: 'POST',
        headers: { 'Idempotency-Key': `bkg-reject-${bookingId}-${Date.now()}` },
        body: { reason: reason ?? null },
      },
    );
    return {
      data: mapBookingResponse(updated),
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async cancelBooking(
    bookingId: string,
    reason?: string,
  ): Promise<ServiceResult<Booking>> {
    const updated = await apiRequest<BackendBookingResponse>(
      `/bookings/${bookingId}/cancel`,
      {
        method: 'POST',
        headers: { 'Idempotency-Key': `bkg-cancel-${bookingId}-${Date.now()}` },
        body: { reason: reason ?? null },
      },
    );
    return {
      data: mapBookingResponse(updated),
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async assignBookingResources(
    bookingId: string,
    input: { vehicleId: string; driverId?: string | null; notes?: string | null },
  ): Promise<ServiceResult<Booking>> {
    const updated = await apiRequest<BackendBookingResponse>(
      `/bookings/${bookingId}/assign`,
      {
        method: 'POST',
        headers: { 'Idempotency-Key': `bkg-assign-${bookingId}-${Date.now()}` },
        body: {
          vehicle_id: input.vehicleId,
          driver_id: input.driverId ?? null,
          notes: input.notes ?? null,
        },
      },
    );
    return {
      data: mapBookingResponse(updated),
      source: 'api',
      generatedAt: new Date().toISOString(),
    };
  },

  async listAssignments(): Promise<ServiceResult<Assignment[]>> {
    if (isFastApiMode()) {
      const bookings = await apiRequest<BackendBookingResponse[]>('/bookings');
      return {
        data: mapAssignmentsFromBookings(bookings),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    return simulateMockLatency({
      data: [...assignmentsStore],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getEarningsSummary(): Promise<ServiceResult<EarningsPoint[]>> {
    if (isFastApiMode()) {
      // Backend does not expose a monthly earnings analytics endpoint yet
      return {
        data: [],
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    return simulateMockLatency({
      data: [...earningsSeries],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async listNotifications(role?: UserRole): Promise<ServiceResult<Notification[]>> {
    if (isFastApiMode()) {
      return notificationService.listByRole(role ?? 'business');
    }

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
    if (isFastApiMode()) {
      const updated = await notificationService.markRead(id);
      const list = await this.listNotifications();
      return {
        data: list.data.map((n) => (n.id === id ? updated : n)),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    notificationsStore = notificationsStore.map((n) =>
      n.id === id ? { ...n, isRead: true } : n,
    );
    return this.listNotifications();
  },

  async listComplaints(): Promise<ServiceResult<ComplaintRecord[]>> {
    if (isFastApiMode()) {
      // Backend does not expose a complaints endpoint yet
      return {
        data: [],
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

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
    if (isFastApiMode()) {
      return {
        data: [],
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    complaintsStore = complaintsStore.map((c) =>
      c.id === id ? { ...c, status } : c,
    );
    return this.listComplaints();
  },

  async listAuditLogs(): Promise<ServiceResult<AuditLogEntry[]>> {
    if (isFastApiMode()) {
      // Backend does not expose a public audit-log endpoint yet
      return {
        data: [],
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    return simulateMockLatency({
      data: [...auditLogs],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getLiveVehicles(): Promise<ServiceResult<typeof mockDatabase.vehicles>> {
    if (isFastApiMode()) {
      return vehicleService.list();
    }

    return simulateMockLatency({
      data: [...mockDatabase.vehicles],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },
};

export { mapBackendNotification };
