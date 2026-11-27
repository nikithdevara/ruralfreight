import { ArrowRight, GitCompare } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import type { CompatibleShipmentPair } from '@/services/poolingService';
import { formatWeightKg } from '@/lib/utils';

export function ShipmentCompatibilityCard({
  pair,
}: {
  pair: CompatibleShipmentPair;
}) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-start justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-teal-subtle text-teal">
            <GitCompare className="h-4 w-4" />
          </div>
          <div>
            <CardTitle className="text-sm">
              {pair.shipmentA.referenceCode} + {pair.shipmentB.referenceCode}
            </CardTitle>
            <p className="text-xs text-ink-secondary">
              Illustrative compatibility match (Demo)
            </p>
          </div>
        </div>
        <Badge variant="teal">{pair.compatibilityScorePct}% Fit (Demo)</Badge>
      </CardHeader>

      <CardContent className="space-y-4">
        <div className="grid gap-2 sm:grid-cols-2">
          <div className="rounded-md border border-border-subtle bg-canvas p-3 text-xs">
            <p className="font-semibold text-ink-primary">
              {pair.shipmentA.businessName}
            </p>
            <p className="text-ink-secondary">
              {pair.shipmentA.pickupLocation.town} → {pair.shipmentA.dropLocation.town}
            </p>
            <p className="mt-1 font-medium tabular-nums">
              {formatWeightKg(pair.shipmentA.cargo.weightKg)}
            </p>
          </div>
          <div className="rounded-md border border-border-subtle bg-canvas p-3 text-xs">
            <p className="font-semibold text-ink-primary">
              {pair.shipmentB.businessName}
            </p>
            <p className="text-ink-secondary">
              {pair.shipmentB.pickupLocation.town} → {pair.shipmentB.dropLocation.town}
            </p>
            <p className="mt-1 font-medium tabular-nums">
              {formatWeightKg(pair.shipmentB.cargo.weightKg)}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-2 text-xs">
          <div className="rounded bg-canvas px-2.5 py-2">
            <p className="text-[11px] text-ink-secondary">Route</p>
            <p className="font-semibold text-ink-primary">{pair.routeCompatibility}</p>
          </div>
          <div className="rounded bg-canvas px-2.5 py-2">
            <p className="text-[11px] text-ink-secondary">Time Window</p>
            <p className="font-semibold text-ink-primary">{pair.timeCompatibility}</p>
          </div>
          <div className="rounded bg-canvas px-2.5 py-2">
            <p className="text-[11px] text-ink-secondary">Est. Savings</p>
            <p className="font-semibold text-success tabular-nums">
              ~{pair.estimatedSavingsPct}% (Demo)
            </p>
          </div>
        </div>

        <div className="flex items-center justify-between border-t border-border-subtle pt-3">
          <span className="text-xs text-ink-secondary tabular-nums">
            Combined: {formatWeightKg(pair.estimatedCombinedWeightKg)}
          </span>
          <Button size="sm" variant="outline" asChild>
            <Link to={`/business/pooling/${pair.poolingGroupId}`}>
              Inspect Proposal
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
