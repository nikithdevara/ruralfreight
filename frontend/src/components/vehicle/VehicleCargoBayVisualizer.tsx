import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { cn, formatWeightKg } from '@/lib/utils';
import type { Shipment, Vehicle } from '@/types';

const BLOCK_COLORS = [
  'bg-navy text-white border-navy',
  'bg-blue text-white border-blue',
  'bg-teal text-white border-teal',
];

export function VehicleCargoBayVisualizer({
  vehicle,
  shipments,
}: {
  vehicle: Vehicle;
  shipments: Shipment[];
}) {
  const usedWeight = shipments.reduce((acc, s) => acc + s.cargo.weightKg, 0);
  const usedVolume = Number(
    shipments.reduce((acc, s) => acc + s.cargo.volumeCubicM, 0).toFixed(2),
  );
  const maxWeight = Math.max(1, vehicle.capacity.maxWeightKg);
  const maxVolume = Math.max(1, vehicle.capacity.maxVolumeCubicM);
  const weightPct = Math.min(100, Math.round((usedWeight / maxWeight) * 100));
  const volumePct = Math.min(100, Math.round((usedVolume / maxVolume) * 100));
  const remainingWeight = Math.max(0, maxWeight - usedWeight);
  const freePct = Math.max(0, 100 - weightPct);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-3">
        <div>
          <CardTitle className="text-base">
            Cargo Bay Allocation — {vehicle.registrationNumber}
          </CardTitle>
          <p className="text-xs text-ink-secondary">
            {vehicle.modelName} · {vehicle.capacity.deckLengthFt}ft ×{' '}
            {vehicle.capacity.deckWidthFt}ft deck (Sample visual allocation)
          </p>
        </div>
        <Badge variant={weightPct > 90 ? 'warning' : 'teal'}>
          {weightPct}% Payload Used
        </Badge>
      </CardHeader>

      <CardContent className="space-y-5">
        {/* Truck & Cargo Bay Visual */}
        <div className="rounded-xl border border-border-subtle bg-canvas p-4">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-end">
            {/* Cargo Box */}
            <div className="flex-1 rounded-lg border-2 border-navy/30 bg-surface p-2.5">
              <div className="mb-2 flex items-center justify-between text-[11px] font-medium text-ink-secondary">
                <span>Cargo Deck ({vehicle.capacity.isCovered ? 'Covered Body' : 'Open Deck'})</span>
                <span className="tabular-nums">
                  {formatWeightKg(usedWeight)} / {formatWeightKg(maxWeight)}
                </span>
              </div>

              <div className="flex min-h-24 w-full overflow-hidden rounded-md border border-border-subtle bg-canvas">
                {shipments.map((s, idx) => {
                  const sharePct = Math.max(
                    12,
                    Math.round((s.cargo.weightKg / maxWeight) * 100),
                  );
                  return (
                    <div
                      key={s.id}
                      style={{ width: `${sharePct}%` }}
                      className={cn(
                        'flex flex-col justify-between border-r border-white/25 p-2.5 text-left',
                        BLOCK_COLORS[idx % BLOCK_COLORS.length],
                      )}
                    >
                      <div className="flex items-center justify-between gap-1 text-[10px] font-semibold opacity-90">
                        <span className="truncate">{s.referenceCode}</span>
                        <span className="tabular-nums">{s.cargo.weightKg}kg</span>
                      </div>
                      <p className="mt-2 truncate text-[11px] font-medium">
                        {s.businessName}
                      </p>
                      <p className="truncate text-[10px] opacity-80">
                        {s.cargo.packageCount} {s.cargo.packageUnit} ·{' '}
                        {s.cargo.volumeCubicM} m³
                      </p>
                    </div>
                  );
                })}
                {freePct > 0 && (
                  <div
                    style={{ width: `${freePct}%` }}
                    className="flex flex-col items-center justify-center border-l border-dashed border-border-subtle p-2 text-center text-[11px] text-ink-muted"
                  >
                    <span className="font-medium">Available</span>
                    <span className="tabular-nums">{formatWeightKg(remainingWeight)}</span>
                  </div>
                )}
              </div>
            </div>

            {/* Simplified Cab Silhouette */}
            <div className="hidden h-24 w-24 shrink-0 flex-col items-center justify-center rounded-lg rounded-tr-2xl border-2 border-navy/30 bg-navy text-white lg:flex">
              <div className="h-8 w-14 rounded-tr-lg bg-blue-subtle/25" />
              <span className="mt-2 text-[10px] font-semibold tracking-wide uppercase">
                Cab
              </span>
            </div>
          </div>
        </div>

        {/* Weight & Volume Utilization Meters */}
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5 rounded-lg border border-border-subtle bg-canvas p-3">
            <div className="flex justify-between text-xs">
              <span className="text-ink-secondary">Weight Utilization</span>
              <span className="font-semibold text-ink-primary tabular-nums">
                {formatWeightKg(usedWeight)} / {formatWeightKg(maxWeight)} ({weightPct}%)
              </span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-border-subtle">
              <div
                className="h-full rounded-full bg-navy"
                style={{ width: `${weightPct}%` }}
              />
            </div>
          </div>

          <div className="space-y-1.5 rounded-lg border border-border-subtle bg-canvas p-3">
            <div className="flex justify-between text-xs">
              <span className="text-ink-secondary">Volume Utilization</span>
              <span className="font-semibold text-ink-primary tabular-nums">
                {usedVolume} m³ / {maxVolume} m³ ({volumePct}%)
              </span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-border-subtle">
              <div
                className="h-full rounded-full bg-teal"
                style={{ width: `${volumePct}%` }}
              />
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
