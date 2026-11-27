import { useState } from 'react';
import { Gauge, Info, Layers, Package, Plus, Route, Truck, Wallet } from 'lucide-react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { StatCard } from '@/components/common/StatCard';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { VehicleCargoBayVisualizer } from '@/components/vehicle/VehicleCargoBayVisualizer';
import { useRoleDashboard } from '@/hooks/useRoleDashboard';
import { cn, formatWeightKg } from '@/lib/utils';

const KPI_ICONS = [Truck, Layers, Gauge, Wallet];

export function TransporterDashboardPage() {
  const { data, isLoading } = useRoleDashboard('transporter');
  const summary = data?.data;
  const [selectedVehicleId, setSelectedVehicleId] = useState<string>('veh-01');

  const vehicles = summary?.sampleVehicles ?? [];
  const activeVehicle =
    vehicles.find((v) => v.id === selectedVehicleId) ?? vehicles[0];
  const pooledShipments = (summary?.sampleShipments ?? []).slice(0, 2);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Transporter Fleet Dashboard"
        description="Moverta & ShipSync inspired fleet capacity overview, cargo bay allocation, and load manifest."
        actions={
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" asChild>
              <Link to="/transporter/vehicles/new">
                <Plus className="h-4 w-4" />
                Add Vehicle
              </Link>
            </Button>
            <Button size="sm" asChild>
              <Link to="/transporter/route-plans/pool-01">
                <Route className="h-4 w-4" />
                Route &amp; Load Plan
              </Link>
            </Button>
          </div>
        }
      />

      {summary && (
        <Alert variant="info">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
          <span className="text-xs leading-relaxed">{summary.disclaimer}</span>
        </Alert>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {isLoading
          ? Array.from({ length: 4 }).map((_, idx) => (
              <Card key={idx} className="h-28 animate-pulse bg-surface" />
            ))
          : summary?.kpis.map((kpi, idx) => (
              <StatCard
                key={kpi.id}
                label={kpi.label}
                value={kpi.value}
                helperText={kpi.helperText}
                tone={kpi.tone}
                icon={KPI_ICONS[idx]}
              />
            ))}
      </div>

      {/* 3-Column Moverta TMS (#4) + ShipSync (#6) Fleet Workspace */}
      <div className="grid gap-5 xl:grid-cols-12">
        {/* Left: Vehicles List */}
        <Card className="xl:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between pb-3">
            <div>
              <CardTitle className="text-sm">Vehicles</CardTitle>
              <p className="text-[11px] text-ink-secondary">Select unit</p>
            </div>
            <Button variant="ghost" size="sm" asChild>
              <Link to="/transporter/vehicles">All</Link>
            </Button>
          </CardHeader>
          <CardContent className="space-y-2.5">
            {vehicles.map((v, idx) => {
              const util = summary?.utilizationSeries[idx]?.usedPct ?? 65;
              const isSelected = activeVehicle?.id === v.id;
              return (
                <button
                  key={v.id}
                  type="button"
                  onClick={() => setSelectedVehicleId(v.id)}
                  className={cn(
                    'w-full rounded-lg border p-3 text-left transition-colors',
                    isSelected
                      ? 'border-blue bg-blue-subtle/40'
                      : 'border-border-subtle bg-canvas hover:bg-surface',
                  )}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-xs font-semibold text-ink-primary">
                        {v.registrationNumber}
                      </p>
                      <p className="text-[11px] text-ink-secondary">{v.modelName}</p>
                    </div>
                    <StatusBadge status={v.status} />
                  </div>
                  <div className="mt-2 space-y-1">
                    <div className="flex justify-between text-[11px] text-ink-secondary">
                      <span>{v.baseTown}</span>
                      <span className="font-semibold text-ink-primary tabular-nums">
                        {util}%
                      </span>
                    </div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-border-subtle">
                      <div
                        className="h-full rounded-full bg-teal"
                        style={{ width: `${util}%` }}
                      />
                    </div>
                  </div>
                </button>
              );
            })}
          </CardContent>
        </Card>

        {/* Center: Cargo Bay + Section Load Gauges */}
        <div className="space-y-4 xl:col-span-6">
          {activeVehicle && (
            <>
              <VehicleCargoBayVisualizer
                vehicle={activeVehicle}
                shipments={pooledShipments}
              />
              <div className="grid gap-3 sm:grid-cols-3">
                <Card>
                  <CardContent className="p-4">
                    <p className="text-[11px] font-medium text-ink-secondary">
                      Rear Axle / Section 1
                    </p>
                    <p className="mt-1 text-xl font-bold text-navy tabular-nums">
                      72%
                    </p>
                    <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-border-subtle">
                      <div className="h-full w-[72%] rounded-full bg-teal" />
                    </div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4">
                    <p className="text-[11px] font-medium text-ink-secondary">
                      Center Bay / Section 2
                    </p>
                    <p className="mt-1 text-xl font-bold text-blue tabular-nums">
                      94%
                    </p>
                    <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-border-subtle">
                      <div className="h-full w-[94%] rounded-full bg-blue" />
                    </div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-4">
                    <p className="text-[11px] font-medium text-ink-secondary">
                      Front Reserve
                    </p>
                    <p className="mt-1 text-xl font-bold text-ink-primary tabular-nums">
                      23%
                    </p>
                    <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-border-subtle">
                      <div className="h-full w-[23%] rounded-full bg-navy" />
                    </div>
                  </CardContent>
                </Card>
              </div>
            </>
          )}
        </div>

        {/* Right: Loaded Space & Added Loads Panel (Moverta #4) */}
        <Card className="xl:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between pb-3">
            <div>
              <CardTitle className="text-sm">Loaded Space</CardTitle>
              <p className="text-[11px] text-ink-secondary">Added corridor loads</p>
            </div>
            <Badge variant="teal">2 Lots</Badge>
          </CardHeader>
          <CardContent className="space-y-3">
            {pooledShipments.map((s) => (
              <div
                key={s.id}
                className="rounded-lg border border-border-subtle bg-canvas p-3 text-xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-1.5 font-semibold text-navy">
                    <Package className="h-3.5 w-3.5 text-blue" />
                    {s.referenceCode}
                  </span>
                  <span className="font-semibold tabular-nums">
                    {formatWeightKg(s.cargo.weightKg)}
                  </span>
                </div>
                <p className="mt-1 font-medium text-ink-primary">
                  {s.businessName}
                </p>
                <p className="text-[11px] text-ink-secondary">
                  {s.cargo.packageCount} {s.cargo.packageUnit} ·{' '}
                  {s.cargo.volumeCubicM} m³
                </p>
              </div>
            ))}
            <Button variant="outline" size="sm" asChild className="w-full">
              <Link to="/transporter/loads/pool-01">Review Pool &amp; Accept</Link>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
