import { Badge, type BadgeProps } from '@/components/ui/badge';

const STATUS_MAP: Record<string, { label: string; variant: BadgeProps['variant'] }> = {
  submitted: { label: 'Submitted', variant: 'blue' },
  pooling_matched: { label: 'Matched (Sample)', variant: 'teal' },
  proposed: { label: 'Proposed', variant: 'warning' },
  approved: { label: 'Approved', variant: 'success' },
  in_transit: { label: 'In Transit', variant: 'blue' },
  delivered: { label: 'Delivered', variant: 'success' },
  available: { label: 'Available', variant: 'success' },
  assigned: { label: 'Assigned', variant: 'navy' },
  maintenance: { label: 'Maintenance', variant: 'warning' },
  cancelled: { label: 'Cancelled', variant: 'error' },
};

export function StatusBadge({ status }: { status: string }) {
  const mapped = STATUS_MAP[status] ?? { label: status, variant: 'neutral' as const };
  return <Badge variant={mapped.variant}>{mapped.label}</Badge>;
}
