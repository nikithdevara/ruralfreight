import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { routeService, type EditableStopMeta } from '@/services/routeService';
import type { RouteStop } from '@/types';

export function useRoutePlan(id: string | undefined) {
  return useQuery({
    queryKey: ['route-plan', id],
    queryFn: () => routeService.getRoutePlan(id ?? 'pool-01'),
  });
}

export function useUpdateRouteStop(routeId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      stopId,
      patch,
    }: {
      stopId: string;
      patch: Partial<RouteStop> & { meta?: EditableStopMeta };
    }) => routeService.updateStop(stopId, patch),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['route-plan', routeId] });
    },
  });
}

export function useReorderRouteStops(routeId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ fromIndex, toIndex }: { fromIndex: number; toIndex: number }) =>
      routeService.reorderStops(fromIndex, toIndex),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['route-plan', routeId] });
    },
  });
}

export function useSimulateOptimizeRoute(routeId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => routeService.simulateOptimize(),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['route-plan', routeId] });
    },
  });
}
