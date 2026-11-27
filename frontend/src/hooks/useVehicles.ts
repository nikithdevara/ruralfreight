import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { vehicleService, type CreateVehicleInput } from '@/services/vehicleService';
import type { VehicleStatus } from '@/types';

export function useVehicles() {
  return useQuery({
    queryKey: ['vehicles'],
    queryFn: () => vehicleService.list(),
  });
}

export function useCreateVehicle() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (input: CreateVehicleInput) => vehicleService.create(input),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['vehicles'] });
      void qc.invalidateQueries({ queryKey: ['role-dashboard'] });
    },
  });
}

export function useUpdateVehicleStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: VehicleStatus }) =>
      vehicleService.updateStatus(id, status),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['vehicles'] });
    },
  });
}
