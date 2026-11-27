import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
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
import { formatInr } from '@/lib/utils';

export function AdminBookingsPage() {
  const { data } = useBookings();
  const bookings = data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Booking & Assignment Management"
        description="Monitor confirmed shipper bookings and transporter dispatches."
      />

      <Card>
        <CardContent className="p-4 sm:p-5">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Booking ID</TableHead>
                <TableHead>Pool Group</TableHead>
                <TableHead>Shipment</TableHead>
                <TableHead>Transporter</TableHead>
                <TableHead>Agreed Share</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {bookings.map((b) => (
                <TableRow key={b.id}>
                  <TableCell className="font-semibold text-navy">{b.id}</TableCell>
                  <TableCell>{b.poolingGroupId}</TableCell>
                  <TableCell>{b.shipmentId}</TableCell>
                  <TableCell>{b.transporterId}</TableCell>
                  <TableCell className="tabular-nums">
                    {formatInr(b.agreedAmountInr)}
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={b.status} />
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
