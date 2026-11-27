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

export function PoolingProposalsPage() {
  const { data, isLoading } = usePoolingProposals();
  const proposals = data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Pooling Proposals"
        description="Review combined shipment groups, vehicle fit, and shared cost allocations."
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Demo Proposals: Grouped loads, distances, and pooled cost estimates
          represent illustrative sample proposals.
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
                    <Layers className="h-4 w-4 text-teal" />
                    <CardTitle className="text-base">{group.code}</CardTitle>
                  </div>
                  <p className="mt-1 text-xs text-ink-secondary">
                    {group.corridorName}
                  </p>
                </div>
                <StatusBadge status={group.status} />
              </CardHeader>

              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-3 rounded-lg border border-border-subtle bg-canvas p-3 text-xs sm:grid-cols-4">
                  <div>
                    <p className="text-ink-secondary">Businesses</p>
                    <p className="font-semibold tabular-nums">
                      {shipments.length} Firms
                    </p>
                  </div>
                  <div>
                    <p className="text-ink-secondary">Combined</p>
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
                    <p className="font-semibold text-navy tabular-nums">
                      {formatInr(group.estimatedTotalCostInr)}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2">
                  <Badge variant="teal">
                    {group.recommendedVehicleType} · {group.estimatedUtilizationPct}% Fit
                  </Badge>
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm" asChild>
                      <Link to={`/business/routes/${group.id}`}>Route Map</Link>
                    </Button>
                    <Button size="sm" asChild>
                      <Link to={`/business/pooling/${group.id}`}>
                        Review Proposal
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
