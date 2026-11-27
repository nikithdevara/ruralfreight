import { ArrowLeft } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { RoutePlannerWorkspace } from '@/components/maps/RoutePlannerWorkspace';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { VehicleCargoBayVisualizer } from '@/components/vehicle/VehicleCargoBayVisualizer';
import { usePoolingProposal } from '@/hooks/usePooling';

export function AssignmentDetailPage() {
  const { id } = useParams();
  const { data } = usePoolingProposal('pool-01');
  const detail = data?.data;

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Assignment ${id ?? 'asg-01'}`}
        description="Assigned vehicle, participating shipments, and route stop plan."
        actions={
          <Button variant="outline" size="sm" asChild>
            <Link to="/transporter/assignments">
              <ArrowLeft className="h-4 w-4" />
              All Assignments
            </Link>
          </Button>
        }
      />

      {detail && (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Assignment Summary</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-3 text-xs sm:grid-cols-3">
              <div>
                <p className="text-ink-secondary">Corridor</p>
                <p className="font-semibold">{detail.group.corridorName}</p>
              </div>
              <div>
                <p className="text-ink-secondary">Vehicle</p>
                <p className="font-semibold">
                  {detail.suggestedVehicle.registrationNumber}
                </p>
              </div>
              <div>
                <p className="text-ink-secondary">Driver</p>
                <p className="font-semibold">Venkatesh Babu (+91 97012 77889)</p>
              </div>
            </CardContent>
          </Card>

          <VehicleCargoBayVisualizer
            vehicle={detail.suggestedVehicle}
            shipments={detail.shipments}
          />

          <RoutePlannerWorkspace routeId={detail.group.id} />
        </>
      )}
    </div>
  );
}
