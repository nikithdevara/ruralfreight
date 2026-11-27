import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import type {
  DriverTrip,
  DriverTripStop,
  StopConfirmationProof,
} from '@/data/mockDatabase';
import { driverTripService } from '@/services/driverTripService';

export function useDriverTrips() {
  return useQuery({
    queryKey: ['driver-trips'],
    queryFn: () => driverTripService.list(),
  });
}

export function useDriverTrip(id: string | undefined) {
  return useQuery({
    queryKey: ['driver-trips', id],
    queryFn: () => driverTripService.getById(id!),
    enabled: Boolean(id),
  });
}

export function useUpdateDriverTripStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ tripId, status }: { tripId: string; status: DriverTrip['status'] }) =>
      driverTripService.updateTripStatus(tripId, status),
    onSuccess: (_, vars) => {
      void qc.invalidateQueries({ queryKey: ['driver-trips'] });
      void qc.invalidateQueries({ queryKey: ['driver-trips', vars.tripId] });
    },
  });
}

export function useUpdateDriverStopStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      tripId,
      stopId,
      status,
      proof,
    }: {
      tripId: string;
      stopId: string;
      status: DriverTripStop['status'];
      proof?: StopConfirmationProof;
    }) => driverTripService.updateStopStatus(tripId, stopId, status, proof),
    onSuccess: (_, vars) => {
      void qc.invalidateQueries({ queryKey: ['driver-trips'] });
      void qc.invalidateQueries({ queryKey: ['driver-trips', vars.tripId] });
    },
  });
}

export function useReportStopIssue() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      tripId,
      stopId,
      issueNote,
    }: {
      tripId: string;
      stopId: string;
      issueNote: string;
    }) => driverTripService.reportStopIssue(tripId, stopId, issueNote),
    onSuccess: (_, vars) => {
      void qc.invalidateQueries({ queryKey: ['driver-trips'] });
      void qc.invalidateQueries({ queryKey: ['driver-trips', vars.tripId] });
    },
  });
}
