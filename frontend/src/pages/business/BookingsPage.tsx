import { useState } from 'react';
import { CheckCircle2 } from 'lucide-react';
import { Link } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { useBookings } from '@/hooks/useOperations';
import { cn, formatInr } from '@/lib/utils';

const TABS = [
  { id: 'all', label: 'All' },
  { id: 'confirmed', label: 'Upcoming' },
  { id: 'in_progress', label: 'In Progress' },
  { id: 'completed', label: 'Completed' },
  { id: 'cancelled', label: 'Cancelled' },
] as const;

export function BookingsPage() {
  const { data } = useBookings();
  const [tab, setTab] = useState<string>('all');

  const items = (data?.data ?? []).filter(
    (b) => tab === 'all' || b.status === tab,
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Bookings"
        description="Confirmed pooled transport bookings and active corridor dispatches."
      />

      <Card>
        <CardContent className="space-y-4 p-4 sm:p-5">
          <div className="flex flex-wrap gap-1.5">
            {TABS.map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setTab(t.id)}
                className={cn(
                  'rounded-md px-3 py-1.5 text-xs font-medium',
                  tab === t.id
                    ? 'bg-navy text-white'
                    : 'bg-canvas text-ink-secondary hover:text-ink-primary',
                )}
              >
                {t.label}
              </button>
            ))}
          </div>

          {items.length === 0 ? (
            <EmptyState
              icon={CheckCircle2}
              title="No bookings in this status"
              description="Approve a pooling proposal to generate a confirmed transport booking."
            />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Booking ID</TableHead>
                  <TableHead>Pool Group</TableHead>
                  <TableHead>Shipment</TableHead>
                  <TableHead>Agreed Share</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Action</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {items.map((b) => (
                  <TableRow key={b.id}>
                    <TableCell className="font-semibold text-navy">{b.id}</TableCell>
                    <TableCell>{b.poolingGroupId}</TableCell>
                    <TableCell>{b.shipmentId}</TableCell>
                    <TableCell className="tabular-nums">
                      {formatInr(b.agreedAmountInr)}
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={b.status} />
                    </TableCell>
                    <TableCell className="text-right">
                      <Button variant="ghost" size="sm" asChild>
                        <Link to={`/business/tracking/${b.shipmentId}`}>
                          Track
                        </Link>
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
