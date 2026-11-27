import { ArrowRight, Info, Layers } from 'lucide-react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { usePoolingProposals } from '@/hooks/usePooling';
import { formatDistanceKm, formatInr, formatWeightKg } from '@/lib/utils';

export function AvailableLoadsPage() {
  const { data, isLoading } = usePoolingProposals();
  const proposals = data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Available Load Opportunities"
        description="Pooled regional shipment groups matched to your fleet capacity."
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Demo Opportunities: Estimated payouts and utilization fit are sample
          values for prototype walkthroughs.
        </span>
      </Alert>

      {isLoading ? (
        <div className="h-48 animate-pulse rounded-xl bg-surface" />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {proposals.map(({ group, shipments }) => (
            <Card key={group.id}>
              <CardHeader className="flex flex-row items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <Layers className="h-4 w-4 text-blue" />
                    <CardTitle className="text-base">{group.code}</CardTitle>
                  </div>
                  <p className="mt-1 text-xs text-ink-secondary">
                    {group.corridorName}
                  </p>
                </div>
                <StatusBadge status={group.status} />
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-3 gap-2 rounded-lg border border-border-subtle bg-canvas p-3 text-xs">
                  <div>
                    <p className="text-ink-secondary">Shipments</p>
                    <p className="font-semibold tabular-nums">{shipments.length}</p>
                  </div>
                  <div>
                    <p className="text-ink-secondary">Combined Weight</p>
                    <p className="font-semibold tabular-nums">
                      {formatWeightKg(group.totalWeightKg)}
                    </p>
                  </div>
                  <div>
                    <p className="text-ink-secondary">Est. Payout</p>
                    <p className="font-semibold text-success tabular-nums">
                      {formatInr(group.estimatedTotalCostInr)}
                    </p>
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <Badge variant="navy">
                    {formatDistanceKm(group.estimatedDistanceKm)} ·{' '}
                    {group.recommendedVehicleType}
                  </Badge>
                  <Button size="sm" asChild>
                    <Link to={`/transporter/loads/${group.id}`}>
                      Inspect &amp; Accept
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
