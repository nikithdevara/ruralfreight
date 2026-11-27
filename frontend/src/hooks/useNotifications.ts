import { useQuery } from '@tanstack/react-query';
import { notificationService } from '@/services/notificationService';
import type { UserRole } from '@/types';

export function useNotifications(role: UserRole | undefined) {
  return useQuery({
    queryKey: ['notifications', role],
    queryFn: () => notificationService.listByRole(role!),
    enabled: Boolean(role),
  });
}
