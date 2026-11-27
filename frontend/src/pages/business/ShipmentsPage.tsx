import { useMemo, useState } from 'react';
import { Package, PackagePlus, Search } from 'lucide-react';
import { Link } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { useShipments } from '@/hooks/useShipments';
import { cn, formatInr, formatWeightKg } from '@/lib/utils';

const STATUS_TABS = [
  { id: 'all', label: 'All' },
  { id: 'submitted', label: 'Submitted' },
  { id: 'pooling_matched', label: 'Matched' },
  { id: 'proposed', label: 'Proposed' },
  { id: 'in_transit', label: 'In Transit' },
  { id: 'delivered', label: 'Delivered' },
  { id: 'cancelled', label: 'Cancelled' },
] as const;

export function ShipmentsPage() {
  const { data, isLoading } = useShipments();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');

  const shipments = data?.data ?? [];

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return shipments.filter((s) => {
      const matchesStatus = statusFilter === 'all' || s.status === statusFilter;
      const matchesQuery =
        !q ||
        s.referenceCode.toLowerCase().includes(q) ||
        s.pickupLocation.town.toLowerCase().includes(q) ||
        s.dropLocation.town.toLowerCase().includes(q) ||
        s.cargo.description.toLowerCase().includes(q);
      return matchesStatus && matchesQuery;
    });
  }, [shipments, search, statusFilter]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Shipments"
        description="Track, search, and manage your regional shipments and pooling eligibility."
        actions={
          <Button size="sm" asChild>
            <Link to="/business/shipments/new">
              <PackagePlus className="h-4 w-4" />
              Create Shipment
            </Link>
          </Button>
        }
      />

      <Card>
        <CardContent className="space-y-4 p-4 sm:p-5">
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
            <div className="flex flex-wrap gap-1.5">
              {STATUS_TABS.map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setStatusFilter(tab.id)}
                  className={cn(
                    'rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors',
                    statusFilter === tab.id
                      ? 'bg-navy text-white'
                      : 'bg-canvas text-ink-secondary hover:text-ink-primary',
                  )}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <div className="relative w-full sm:w-64">
              <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-ink-muted" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search ID, town, or cargo..."
                className="pl-9"
              />
            </div>
          </div>

          {isLoading ? (
            <div className="h-40 animate-pulse rounded-lg bg-canvas" />
          ) : filtered.length === 0 ? (
            <EmptyState
              icon={Package}
              title="No matching shipments"
              description="Try clearing your search filter or create a new shipment to begin."
              action={
                <Button size="sm" asChild>
                  <Link to="/business/shipments/new">Create Shipment</Link>
                </Button>
              }
            />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Shipment ID</TableHead>
                  <TableHead>Pickup</TableHead>
                  <TableHead>Delivery</TableHead>
                  <TableHead>Cargo</TableHead>
                  <TableHead>Weight</TableHead>
                  <TableHead>Pickup Date</TableHead>
                  <TableHead>Solo Est.</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Action</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filtered.map((s) => (
                  <TableRow key={s.id}>
                    <TableCell className="font-semibold text-navy">
                      {s.referenceCode}
                    </TableCell>
                    <TableCell>{s.pickupLocation.town}</TableCell>
                    <TableCell>{s.dropLocation.town}</TableCell>
                    <TableCell className="max-w-48 truncate text-ink-secondary">
                      {s.cargo.description}
                    </TableCell>
                    <TableCell className="tabular-nums">
                      {formatWeightKg(s.cargo.weightKg)}
                    </TableCell>
                    <TableCell className="tabular-nums text-ink-secondary">
                      {s.pickupWindowStart.slice(0, 10)}
                    </TableCell>
                    <TableCell className="tabular-nums">
                      {formatInr(s.estimatedSoloCostInr)}
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={s.status} />
                    </TableCell>
                    <TableCell className="text-right">
                      <Button variant="ghost" size="sm" asChild>
                        <Link to={`/business/shipments/${s.id}`}>Details</Link>
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
