import { useState } from 'react';
import { ArrowLeft, CheckCircle2, Info } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { ConfirmDialog } from '@/components/common/ConfirmDialog';
import { PageHeader } from '@/components/common/PageHeader';
import { RoutePlannerWorkspace } from '@/components/maps/RoutePlannerWorkspace';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { VehicleCargoBayVisualizer } from '@/components/vehicle/VehicleCargoBayVisualizer';
import { useApprovePoolingProposal, usePoolingProposal } from '@/hooks/usePooling';

export function LoadProposalDetailPage() {
  const { id } = useParams();
  const { data, isLoading } = usePoolingProposal(id ?? 'pool-01');
  const approveProposal = useApprovePoolingProposal();
  const [confirmOpen, setConfirmOpen] = useState(false);

  const detail = data?.data;

  if (isLoading || !detail) {
    return <div className="h-64 animate-pulse rounded-xl bg-surface" />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Route & Load Plan — ${detail.group.code}`}
        description={detail.group.corridorName}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="outline" size="sm" asChild>
              <Link to="/transporter/loads">
                <ArrowLeft className="h-4 w-4" />
                Available Loads
              </Link>
            </Button>
            {detail.transporterAccepted ? (
              <Badge variant="success">Assignment Accepted</Badge>
            ) : (
              <Button size="sm" onClick={() => setConfirmOpen(true)}>
                <CheckCircle2 className="h-4 w-4" />
                Accept Assignment
              </Button>
            )}
          </div>
        }
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Combined Fleetora-style cargo deck allocation and Routerra-style
          multi-stop route plan (demo data).
        </span>
      </Alert>

      <VehicleCargoBayVisualizer
        vehicle={detail.suggestedVehicle}
        shipments={detail.shipments}
      />

      <RoutePlannerWorkspace routeId={detail.group.id} />

      <ConfirmDialog
        open={confirmOpen}
        onOpenChange={setConfirmOpen}
        title="Accept Pooled Transport Assignment?"
        description={`Confirm ${detail.suggestedVehicle.registrationNumber} for ${detail.group.code} (${detail.group.totalWeightKg} kg total).`}
        confirmLabel="Accept Assignment"
        onConfirm={() => {
          approveProposal.mutate({
            poolId: detail.group.id,
            actor: 'transporter',
            approved: true,
          });
        }}
      />
    </div>
  );
}
