import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { poolingService } from '@/services/poolingService';

export function useCompatibleShipments() {
  return useQuery({
    queryKey: ['compatible-shipments'],
    queryFn: () => poolingService.listCompatiblePairs(),
  });
}

export function usePoolingProposals() {
  return useQuery({
    queryKey: ['pooling-proposals'],
    queryFn: () => poolingService.listProposals(),
  });
}

export function usePoolingProposal(id: string | undefined) {
  return useQuery({
    queryKey: ['pooling-proposals', id],
    queryFn: () => poolingService.getProposalById(id!),
    enabled: Boolean(id),
  });
}

export function useApprovePoolingProposal() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({
      poolId,
      actor,
      approved,
    }: {
      poolId: string;
      actor: 'business' | 'transporter';
      approved: boolean;
    }) => poolingService.approveProposal(poolId, actor, approved),
    onSuccess: (_, vars) => {
      void qc.invalidateQueries({ queryKey: ['pooling-proposals'] });
      void qc.invalidateQueries({ queryKey: ['pooling-proposals', vars.poolId] });
    },
  });
}
