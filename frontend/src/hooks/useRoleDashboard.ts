import { useQuery } from '@tanstack/react-query';
import { dashboardService } from '@/services/dashboardService';
import type { UserRole } from '@/types';

export function useRoleDashboard(role: UserRole) {
  return useQuery({
    queryKey: ['role-dashboard', role],
    queryFn: () => dashboardService.getRoleDashboard(role),
  });
}
