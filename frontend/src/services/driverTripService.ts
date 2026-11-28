import {
  mockDatabase,
  type DriverTrip,
  type DriverTripStop,
  type StopConfirmationProof,
} from '@/data/mockDatabase';
import type { ServiceResult } from '@/types';
import { apiRequest, isFastApiMode, simulateMockLatency } from './apiClient';

interface BackendTripStopShipment {
  id: string;
  shipment_id: string;
  action_type: 'pickup' | 'delivery';
  status: string;
}

interface BackendTripStop {
  id: string;
  stop_sequence: number;
  location_name: string;
  lat: number;
  lng: number;
  planned_arrival_min: number;
  planned_departure_min: number;
  status: 'pending' | 'arrived' | 'completed';
  notes: string | null;
  stop_shipments: BackendTripStopShipment[];
}

interface BackendTripResponse {
  id: string;
  trip_code: string;
  booking_id: string;
  vehicle_id: string;
  status: string;
  scheduled_at: string;
  stops: BackendTripStop[];
}

function formatWindow(arrivalMin: number, depMin: number): string {
  const fmt = (m: number) => {
    const base = 7 * 60 + Math.max(0, m);
    const h = Math.floor(base / 60) % 24;
    const min = base % 60;
    return `${String(h).padStart(2, '0')}:${String(min).padStart(2, '0')}`;
  };
  return `${fmt(arrivalMin)} – ${fmt(depMin)}`;
}

function mapTripStatus(status: string): DriverTrip['status'] {
  if (status === 'completed') return 'completed';
  if (status === 'in_transit' || status === 'en_route_to_pickup') return 'in_progress';
  return 'assigned';
}

function mapBackendTrip(t: BackendTripResponse): DriverTrip {
  const stops: DriverTripStop[] = t.stops.map((s) => {
    const firstShipment = s.stop_shipments[0];
    const stopType: 'pickup' | 'delivery' =
      firstShipment?.action_type === 'delivery' ? 'delivery' : 'pickup';
    const shipmentCode = firstShipment
      ? firstShipment.shipment_id.slice(0, 8).toUpperCase()
      : `STOP-${s.stop_sequence}`;

    return {
      id: s.id,
      sequence: s.stop_sequence,
      stopType,
      businessName: s.location_name,
      shipmentCode,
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
      contactName: 'Yard Coordinator',
      contactPhone: '+91 98480 00000',
      windowLabel: formatWindow(s.planned_arrival_min, s.planned_departure_min),
      cargoSummary: `${s.stop_shipments.length} shipment(s)`,
      status: s.status === 'arrived' || s.status === 'completed' ? s.status : 'pending',
      issueNote: s.notes ?? undefined,
    };
  });

  return {
    id: t.id,
    code: t.trip_code,
    vehicleNumber: `VEH-${t.vehicle_id.slice(0, 6).toUpperCase()}`,
    vehicleModel: 'Assigned Fleet Vehicle',
    corridorLabel: stops.map((s) => s.location.town).join(' → ') || t.trip_code,
    scheduledDate: t.scheduled_at.slice(0, 10),
    totalDistanceKm: 0,
    totalWeightKg: 0,
    status: mapTripStatus(t.status),
    stops,
  };
}

export const driverTripService = {
  async list(): Promise<ServiceResult<DriverTrip[]>> {
    if (isFastApiMode()) {
      const trips = await apiRequest<BackendTripResponse[]>('/trips');
      return {
        data: trips.map(mapBackendTrip),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    return simulateMockLatency({
      data: [...mockDatabase.driverTrips],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getById(id: string): Promise<ServiceResult<DriverTrip | null>> {
    if (isFastApiMode()) {
      const trip = await apiRequest<BackendTripResponse>(`/trips/${id}`);
      return {
        data: mapBackendTrip(trip),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    const found = mockDatabase.driverTrips.find((t) => t.id === id) ?? null;
    return simulateMockLatency({
      data: found,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async updateTripStatus(
    tripId: string,
    status: DriverTrip['status'],
  ): Promise<ServiceResult<DriverTrip | null>> {
    if (isFastApiMode()) {
      if (status === 'in_progress') {
        const updated = await apiRequest<BackendTripResponse>(`/trips/${tripId}/start`, {
          method: 'POST',
          headers: { 'Idempotency-Key': `trip-start-${tripId}-${Date.now()}` },
        });
        return {
          data: mapBackendTrip(updated),
          source: 'api',
          generatedAt: new Date().toISOString(),
        };
      }
      const trip = await apiRequest<BackendTripResponse>(`/trips/${tripId}`);
      return {
        data: mapBackendTrip(trip),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    let updated: DriverTrip | null = null;
    mockDatabase.driverTrips = mockDatabase.driverTrips.map((t) => {
      if (t.id === tripId) {
        updated = { ...t, status };
        return updated;
      }
      return t;
    });
    return simulateMockLatency({
      data: updated,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async updateStopStatus(
    tripId: string,
    stopId: string,
    status: DriverTripStop['status'],
    proof?: StopConfirmationProof,
  ): Promise<ServiceResult<DriverTrip | null>> {
    if (isFastApiMode()) {
      const endpoint =
        status === 'completed'
          ? `/trips/${tripId}/stops/${stopId}/complete`
          : `/trips/${tripId}/stops/${stopId}/arrive`;
      const body =
        status === 'completed'
          ? {
              recipient_name: proof?.recipientName ?? null,
              otp_or_signature_ref:
                proof?.otpEntered ?? proof?.photoName ?? proof?.method ?? null,
              notes: proof ? `Confirmed via ${proof.method} at ${proof.confirmedAt}` : null,
            }
          : undefined;
      const updated = await apiRequest<BackendTripResponse>(endpoint, {
        method: 'POST',
        body,
      });
      return {
        data: mapBackendTrip(updated),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    let updated: DriverTrip | null = null;
    mockDatabase.driverTrips = mockDatabase.driverTrips.map((t) => {
      if (t.id !== tripId) return t;
      const nextStops = t.stops.map((s) =>
        s.id === stopId
          ? {
              ...s,
              status,
              ...(proof ? { confirmationProof: proof } : {}),
            }
          : s,
      );
      const allDone = nextStops.every((s) => s.status === 'completed');
      updated = {
        ...t,
        status: allDone ? 'completed' : 'in_progress',
        stops: nextStops,
      };
      return updated;
    });
    return simulateMockLatency({
      data: updated,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async reportStopIssue(
    tripId: string,
    stopId: string,
    issueNote: string,
  ): Promise<ServiceResult<DriverTrip | null>> {
    if (isFastApiMode()) {
      const updated = await apiRequest<BackendTripResponse>(
        `/trips/${tripId}/stops/${stopId}/issue`,
        {
          method: 'POST',
          body: {
            reason_code: 'stop_issue',
            severity: 'medium',
            notes: issueNote,
          },
        },
      );
      return {
        data: mapBackendTrip(updated),
        source: 'api',
        generatedAt: new Date().toISOString(),
      };
    }

    let updated: DriverTrip | null = null;
    mockDatabase.driverTrips = mockDatabase.driverTrips.map((t) => {
      if (t.id !== tripId) return t;
      const nextStops = t.stops.map((s) =>
        s.id === stopId ? { ...s, issueNote } : s,
      );
      updated = { ...t, stops: nextStops };
      return updated;
    });
    return simulateMockLatency({
      data: updated,
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },
};
