import { CheckCircle2, Info, Layers, MapPin, Package, PackagePlus, ReceiptIndianRupee, Route } from 'lucide-react';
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

const KPI_ICONS = [Package, Layers, Package, ReceiptIndianRupee];

const ORDER_STEPS = [
  { label: 'Submitted', time: '06:30 AM', done: true },
  { label: 'Pooled', time: '07:05 AM', done: true },
  { label: 'In Transit', time: '08:15 AM', done: true },
  { label: 'Delivered', time: 'Est. 11:00 AM', done: false },
];

export function BusinessDashboardPage() {
  const { data, isLoading } = useRoleDashboard('business');
  const summary = data?.data;
  const featured = summary?.sampleShipments[0];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Business Dashboard"
        description="Executive overview of shipments, pooling proposals, and solo-vs-pooled cost estimates."
        actions={
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" asChild>
              <Link to="/business/compatible-shipments">Find Matches</Link>
            </Button>
            <Button size="sm" asChild>
              <Link to="/business/shipments/new">
                <PackagePlus className="h-4 w-4" />
                Create Shipment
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

      {/* ShipSync (#6) inspired middle row: Active Shipment + Order Info Stepper + Savings Chart */}
      <div className="grid gap-6 lg:grid-cols-12">
        {featured && (
          <Card className="lg:col-span-4">
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle className="text-sm">Active Package (Demo)</CardTitle>
                <p className="text-xs text-ink-secondary">{featured.referenceCode}</p>
              </div>
              <StatusBadge status={featured.status} />
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="rounded-lg border border-border-subtle bg-canvas p-4">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-navy">
                    {featured.pickupLocation.town} → {featured.dropLocation.town}
                  </span>
                  <Badge variant="teal">70% Process</Badge>
                </div>
                <div className="mt-2.5 h-2 w-full overflow-hidden rounded-full bg-border-subtle">
                  <div className="h-full w-[70%] rounded-full bg-teal" />
                </div>
                <div className="mt-3 grid grid-cols-3 gap-2 text-xs tabular-nums">
                  <div>
                    <p className="text-ink-secondary">Weight</p>
                    <p className="font-semibold">
                      {formatWeightKg(featured.cargo.weightKg)}
                    </p>
                  </div>
                  <div>
                    <p className="text-ink-secondary">Solo Est.</p>
                    <p className="font-semibold">
                      {formatInr(featured.estimatedSoloCostInr)}
                    </p>
                  </div>
                  <div>
                    <p className="text-ink-secondary">Pool</p>
                    <p className="font-semibold text-blue">POOL-AP-108</p>
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap gap-2">
                <Button variant="outline" size="sm" asChild className="flex-1">
                  <Link to="/business/pooling/pool-01">Review Pool</Link>
                </Button>
                <Button size="sm" asChild className="flex-1">
                  <Link to="/business/routes/pool-01">
                    <Route className="h-3.5 w-3.5" />
                    Route Map
                  </Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        <Card className="lg:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle className="text-sm">Order Info (Demo)</CardTitle>
            <Link
              to="/business/tracking/shp-101"
              className="text-xs font-medium text-blue hover:underline"
            >
              Track
            </Link>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-center justify-between rounded-lg bg-navy p-3 text-xs text-white">
              <span className="font-semibold">GNT → VJA</span>
              <span className="flex items-center gap-1 text-teal">
                <MapPin className="h-3.5 w-3.5" />
                58.4 km
              </span>
            </div>
            <div className="space-y-2.5 pt-1">
              {ORDER_STEPS.map((st) => (
                <div
                  key={st.label}
                  className="flex items-center justify-between text-xs"
                >
                  <span className="flex items-center gap-2 font-medium text-ink-primary">
                    <CheckCircle2
                      className={`h-3.5 w-3.5 ${
                        st.done ? 'text-teal' : 'text-ink-muted'
                      }`}
                    />
                    {st.label}
                  </span>
                  <span className="text-[11px] text-ink-secondary tabular-nums">
                    {st.time}
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="text-sm">
              Solo vs. Pooled Cost Comparison (Demo)
            </CardTitle>
            <p className="text-xs text-ink-secondary">
              Illustrative INR comparison across sample corridors
            </p>
          </CardHeader>
          <CardContent className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary?.costSeries ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
                <XAxis dataKey="corridor" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                <Tooltip />
                <Bar dataKey="soloInr" name="Solo Est. (₹)" fill="#17324D" radius={[4, 4, 0, 0]} />
                <Bar dataKey="pooledInr" name="Pooled Est. (₹)" fill="#13A89E" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle>Recent Shipments (Demo)</CardTitle>
            <p className="text-xs text-ink-secondary">
              Sample corridor loads loaded via dashboardService
            </p>
          </div>
          <Button variant="outline" size="sm" asChild>
            <Link to="/business/shipments">All Shipments</Link>
          </Button>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead>
                <TableHead>Corridor</TableHead>
                <TableHead>Weight</TableHead>
                <TableHead>Solo Est.</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {summary?.sampleShipments.map((s) => (
                <TableRow key={s.id}>
                  <TableCell className="font-semibold">
                    <Link
                      to={`/business/shipments/${s.id}`}
                      className="text-blue hover:underline"
                    >
                      {s.referenceCode}
                    </Link>
                  </TableCell>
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
    </div>
  );
}
