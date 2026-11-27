import { useState } from 'react';
import { History, Search } from 'lucide-react';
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
import { formatInr, formatWeightKg } from '@/lib/utils';

export function DeliveryHistoryPage() {
  const { data } = useShipments();
  const [search, setSearch] = useState('');

  const archived = (data?.data ?? []).filter((s) => {
    const isHistory = s.status === 'delivered' || s.status === 'cancelled';
    const q = search.trim().toLowerCase();
    return (
      isHistory &&
      (!q ||
        s.referenceCode.toLowerCase().includes(q) ||
        s.dropLocation.town.toLowerCase().includes(q))
    );
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Delivery History"
        description="Archive of completed and cancelled shipments."
      />

      <Card>
        <CardContent className="space-y-4 p-4 sm:p-5">
          <div className="relative max-w-sm">
            <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-ink-muted" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search shipment ID or destination..."
              className="pl-9"
            />
          </div>

          {archived.length === 0 ? (
            <EmptyState
              icon={History}
              title="No archived deliveries yet"
              description="Shipments marked as delivered or cancelled will appear here."
              action={
                <Button variant="outline" size="sm" asChild>
                  <Link to="/business/shipments">View Active Shipments</Link>
                </Button>
              }
            />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Reference</TableHead>
                  <TableHead>Corridor</TableHead>
                  <TableHead>Weight</TableHead>
                  <TableHead>Est. Solo</TableHead>
                  <TableHead>Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {archived.map((s) => (
                  <TableRow key={s.id}>
                    <TableCell className="font-semibold text-navy">
                      {s.referenceCode}
                    </TableCell>
                    <TableCell>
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
          )}
        </CardContent>
      </Card>
    </div>
  );
}
