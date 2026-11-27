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
import { useShipments } from '@/hooks/useShipments';
import { formatInr, formatWeightKg } from '@/lib/utils';

export function AdminShipmentsPage() {
  const { data } = useShipments();
  const shipments = data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform Shipments"
        description="Monitor all business shipments across regional corridors."
      />

      <Card>
        <CardContent className="p-4 sm:p-5">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Reference</TableHead>
                <TableHead>Business</TableHead>
                <TableHead>Corridor</TableHead>
                <TableHead>Weight</TableHead>
                <TableHead>Solo Est.</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {shipments.map((s) => (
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
    </div>
  );
}
