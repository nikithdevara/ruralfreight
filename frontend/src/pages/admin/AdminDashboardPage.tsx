import { Activity, AlertTriangle, Info, Layers, Package, Truck, Users } from 'lucide-react';
import { Link } from 'react-router-dom';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { PageHeader } from '@/components/common/PageHeader';
import { StatCard } from '@/components/common/StatCard';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { useRoleDashboard } from '@/hooks/useRoleDashboard';
import { formatInr, formatWeightKg } from '@/lib/utils';

const KPI_ICONS = [Users, Package, Activity, Layers];

const NETWORK_ALERTS = [
  {
    id: 'alt-1',
    title: 'Guntur Mirchi Yard Queue',
    detail: '25 min loading wait reported · CMP-AP-401',
    severity: 'warning' as const,
  },
  {
    id: 'alt-2',
    title: 'POOL-AP-108 Ready for Dispatch',
    detail: '970 kg matched · 86% deck utilization (Demo)',
    severity: 'teal' as const,
  },
  {
    id: 'alt-3',
    title: 'Pending KYC Verification',
    detail: 'GreenHarvest Agro Foods awaiting review',
    severity: 'blue' as const,
  },
];

export function AdminDashboardPage() {
  const { data, isLoading } = useRoleDashboard('admin');
  const summary = data?.data;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform Admin Overview"
        description="GlobalLink & FreightFlow inspired network monitoring, ongoing deliveries, and corridor alerts."
        actions={
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" asChild>
              <Link to="/admin/monitoring">Live Map</Link>
            </Button>
            <Button size="sm" asChild>
              <Link to="/admin/pooling">
                <Activity className="h-4 w-4" />
                Pooling Monitor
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

      {/* Middle Row: Ongoing Deliveries + Corridor Cost Benchmark */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-sm">Ongoing Corridor Pools</CardTitle>
              <p className="text-xs text-ink-secondary">
                Active pooled dispatches (Demo)
              </p>
            </div>
            <Button variant="ghost" size="sm" asChild>
              <Link to="/admin/bookings">Bookings</Link>
            </Button>
          </CardHeader>
          <CardContent className="space-y-3">
            {summary?.samplePools.map((pool) => (
              <div
                key={pool.id}
                className="rounded-lg border border-blue/30 bg-blue-subtle/25 p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="flex items-center gap-2 text-sm font-semibold text-navy">
                    <Truck className="h-4 w-4 text-blue" />
                    {pool.code}
                  </span>
                  <StatusBadge status={pool.status} />
                </div>
                <p className="mt-1 text-xs text-ink-secondary">
                  {pool.corridorName}
                </p>
                <div className="mt-3 grid grid-cols-3 gap-2 border-t border-border-subtle pt-2.5 text-xs tabular-nums">
                  <div>
                    <p className="text-ink-secondary">Distance</p>
                    <p className="font-semibold">{pool.estimatedDistanceKm} km</p>
                  </div>
                  <div>
                    <p className="text-ink-secondary">Weight</p>
                    <p className="font-semibold">{pool.totalWeightKg} kg</p>
                  </div>
                  <div>
                    <p className="text-ink-secondary">Fit</p>
                    <p className="font-semibold text-teal">
                      {pool.estimatedUtilizationPct}%
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="text-sm">
              Corridor Cost Benchmark (Demo)
            </CardTitle>
            <p className="text-xs text-ink-secondary">
              Illustrative solo vs. pooled corridor cost (INR)
            </p>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary?.costSeries ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
                <XAxis dataKey="corridor" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                <Tooltip />
                <Bar dataKey="soloInr" name="Solo Baseline (₹)" fill="#17324D" radius={[4, 4, 0, 0]} />
                <Bar dataKey="pooledInr" name="Pooled Cost (₹)" fill="#2878C8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Bottom Row: Recent Shipments + Network Alerts Feed (GlobalLink #1) */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-8">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-sm">Recent Network Shipments</CardTitle>
            <Button variant="outline" size="sm" asChild>
              <Link to="/admin/shipments">View All</Link>
            </Button>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>ID</TableHead>
                  <TableHead>Business</TableHead>
                  <TableHead>Corridor</TableHead>
                  <TableHead>Weight</TableHead>
                  <TableHead>Solo Est.</TableHead>
                  <TableHead>Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {summary?.sampleShipments.map((s) => (
                  <TableRow key={s.id}>
                    <TableCell className="font-semibold text-navy">
                      {s.referenceCode}
                    </TableCell>
                    <TableCell>{s.businessName}</TableCell>
                    <TableCell className="text-ink-secondary">
                      {s.pickupLocation.town} → {s.dropLocation.town}
                    </TableCell>
                    <TableCell className="tabular-nums">
                      {formatWeightKg(s.cargo.weightKg)}
                    </TableCell>
                    <TableCell className="tabular-nums">
                      {formatInr(s.estimatedSoloCostInr)}
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={s.status} />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        <Card className="lg:col-span-4">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-sm">Operational Alerts</CardTitle>
            <Link
              to="/admin/complaints"
              className="text-xs font-medium text-blue hover:underline"
            >
              View All
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            {NETWORK_ALERTS.map((alt) => (
              <div
                key={alt.id}
                className="flex items-start gap-2.5 rounded-lg border border-border-subtle bg-canvas p-3 text-xs"
              >
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-warning" />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-ink-primary">
                      {alt.title}
                    </span>
                    <Badge variant={alt.severity}>Alert</Badge>
                  </div>
                  <p className="mt-0.5 text-ink-secondary">{alt.detail}</p>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
