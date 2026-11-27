import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  operationsService,
  type ComplaintRecord,
} from '@/services/operationsService';
import type { UserRole } from '@/types';

export function useBookings() {
  return useQuery({
    queryKey: ['bookings'],
    queryFn: () => operationsService.listBookings(),
  });
}

export function useAssignments() {
  return useQuery({
    queryKey: ['assignments'],
    queryFn: () => operationsService.listAssignments(),
  });
}

export function useEarningsSummary() {
  return useQuery({
    queryKey: ['earnings-summary'],
    queryFn: () => operationsService.getEarningsSummary(),
  });
}

export function useRoleNotifications(role?: UserRole) {
  return useQuery({
    queryKey: ['role-notifications', role ?? 'all'],
    queryFn: () => operationsService.listNotifications(role),
  });
}

export function useMarkNotificationRead() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => operationsService.markNotificationRead(id),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['role-notifications'] });
    },
  });
}

export function useComplaints() {
  return useQuery({
    queryKey: ['complaints'],
    queryFn: () => operationsService.listComplaints(),
  });
}

export function useUpdateComplaintStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      id,
      status,
    }: {
      id: string;
      status: ComplaintRecord['status'];
    }) => operationsService.updateComplaintStatus(id, status),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['complaints'] });
    },
  });
}

export function useAuditLogs() {
  return useQuery({
    queryKey: ['audit-logs'],
    queryFn: () => operationsService.listAuditLogs(),
  });
}
