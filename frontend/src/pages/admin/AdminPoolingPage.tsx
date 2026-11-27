import { Info, Layers } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { usePoolingProposals } from '@/hooks/usePooling';
import { formatDistanceKm, formatInr, formatWeightKg } from '@/lib/utils';

export function AdminPoolingPage() {
  const { data } = usePoolingProposals();
  const pools = data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Pooling & Optimization Monitor"
        description="Inspect candidate, approved, and dispatched pooling groups."
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Demo Monitor: Capacity validation and route feasibility figures are
          illustrative prototype records.
        </span>
      </Alert>

      <div className="grid gap-4">
        {pools.map(({ group, shipments, businessApproved, transporterAccepted }) => (
          <Card key={group.id}>
            <CardHeader className="flex flex-row items-center justify-between">
              <div className="flex items-center gap-2">
                <Layers className="h-4 w-4 text-teal" />
                <CardTitle className="text-base">
                  {group.code} — {group.corridorName}
                </CardTitle>
              </div>
              <StatusBadge status={group.status} />
            </CardHeader>
            <CardContent className="grid gap-3 text-xs sm:grid-cols-5">
              <div>
                <p className="text-ink-secondary">Shipments</p>
                <p className="font-semibold">{shipments.length} loads</p>
              </div>
              <div>
                <p className="text-ink-secondary">Total Weight</p>
                <p className="font-semibold tabular-nums">
                  {formatWeightKg(group.totalWeightKg)}
                </p>
              </div>
              <div>
                <p className="text-ink-secondary">Distance</p>
                <p className="font-semibold tabular-nums">
                  {formatDistanceKm(group.estimatedDistanceKm)}
                </p>
              </div>
              <div>
                <p className="text-ink-secondary">Shared Cost</p>
                <p className="font-semibold tabular-nums">
                  {formatInr(group.estimatedTotalCostInr)}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-1.5">
                <Badge variant={businessApproved ? 'success' : 'warning'}>
                  Biz: {businessApproved ? 'Approved' : 'Pending'}
                </Badge>
                <Badge variant={transporterAccepted ? 'success' : 'warning'}>
                  Fleet: {transporterAccepted ? 'Accepted' : 'Pending'}
                </Badge>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
