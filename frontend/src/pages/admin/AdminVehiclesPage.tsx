import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent } from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { useVehicles } from '@/hooks/useVehicles';
import { formatWeightKg } from '@/lib/utils';

export function AdminVehiclesPage() {
  const { data } = useVehicles();
  const vehicles = data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Platform Vehicles"
        description="Inspect registered commercial vehicles, deck dimensions, and availability."
      />

      <Card>
        <CardContent className="p-4 sm:p-5">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Registration</TableHead>
                <TableHead>Model</TableHead>
                <TableHead>Base Town</TableHead>
                <TableHead>Max Payload</TableHead>
                <TableHead>Volume</TableHead>
                <TableHead>Body</TableHead>
                <TableHead>Status</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {vehicles.map((v) => (
                <TableRow key={v.id}>
                  <TableCell className="font-semibold text-navy">
                    {v.registrationNumber}
                  </TableCell>
                  <TableCell>{v.modelName}</TableCell>
                  <TableCell>{v.baseTown}</TableCell>
                  <TableCell className="tabular-nums">
                    {formatWeightKg(v.capacity.maxWeightKg)}
                  </TableCell>
                  <TableCell className="tabular-nums">
                    {v.capacity.maxVolumeCubicM} m³
                  </TableCell>
                  <TableCell>
                    <Badge variant="neutral">
                      {v.capacity.isCovered ? 'Covered' : 'Open'}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <StatusBadge status={v.status} />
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
