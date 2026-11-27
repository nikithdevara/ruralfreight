import {
  mockDatabase,
  type DriverTrip,
  type DriverTripStop,
  type StopConfirmationProof,
} from '@/data/mockDatabase';
import type { ServiceResult } from '@/types';
import { simulateMockLatency } from './apiClient';

export const driverTripService = {
  async list(): Promise<ServiceResult<DriverTrip[]>> {
    return simulateMockLatency({
      data: [...mockDatabase.driverTrips],
      source: 'mock',
      generatedAt: new Date().toISOString(),
    });
  },

  async getById(id: string): Promise<ServiceResult<DriverTrip | null>> {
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
