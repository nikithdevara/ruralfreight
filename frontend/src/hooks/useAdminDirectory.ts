import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import type { AdminUserRecord } from '@/data/mockDatabase';
import { adminService } from '@/services/adminService';

export function useAdminUsers() {
  return useQuery({
    queryKey: ['admin-users'],
    queryFn: () => adminService.listUsers(),
  });
}

export function useUpdateUserVerification() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      userId,
      verificationStatus,
    }: {
      userId: string;
      verificationStatus: AdminUserRecord['verificationStatus'];
    }) => adminService.updateVerification(userId, verificationStatus),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['admin-users'] });
    },
  });
}
