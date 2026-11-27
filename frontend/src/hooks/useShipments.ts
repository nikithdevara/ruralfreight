import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  shipmentService,
  type CreateShipmentInput,
} from '@/services/shipmentService';
import type { ShipmentStatus } from '@/types';

export function useShipments() {
  return useQuery({
    queryKey: ['shipments'],
    queryFn: () => shipmentService.list(),
  });
}

export function useShipment(id: string | undefined) {
  return useQuery({
    queryKey: ['shipments', id],
    queryFn: () => shipmentService.getById(id!),
    enabled: Boolean(id),
  });
}

export function useCreateShipment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (input: CreateShipmentInput) => shipmentService.create(input),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['shipments'] });
      void qc.invalidateQueries({ queryKey: ['role-dashboard'] });
    },
  });
}

export function useUpdateShipmentStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }: { id: string; status: ShipmentStatus }) =>
      shipmentService.updateStatus(id, status),
    onSuccess: (_, vars) => {
      void qc.invalidateQueries({ queryKey: ['shipments'] });
      void qc.invalidateQueries({ queryKey: ['shipments', vars.id] });
    },
  });
}
