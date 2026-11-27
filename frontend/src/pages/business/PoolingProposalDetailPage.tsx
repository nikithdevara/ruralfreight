import { useState } from 'react';
import { ArrowLeft, CheckCircle2, Info, Route, XCircle } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { ConfirmDialog } from '@/components/common/ConfirmDialog';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { CostAllocationVisualizer } from '@/components/pooling/CostAllocationVisualizer';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { VehicleCargoBayVisualizer } from '@/components/vehicle/VehicleCargoBayVisualizer';
import { useApprovePoolingProposal, usePoolingProposal } from '@/hooks/usePooling';

export function PoolingProposalDetailPage() {
  const { id } = useParams();
  const { data, isLoading } = usePoolingProposal(id);
  const approveProposal = useApprovePoolingProposal();
  const [confirmMode, setConfirmMode] = useState<'accept' | 'reject' | null>(null);

  const detail = data?.data;

  if (isLoading || !detail) {
    return <div className="h-64 animate-pulse rounded-xl bg-surface" />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Proposal ${detail.group.code}`}
        description={detail.group.corridorName}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="outline" size="sm" asChild>
              <Link to="/business/pooling">
                <ArrowLeft className="h-4 w-4" />
                All Proposals
              </Link>
            </Button>
            <Button variant="outline" size="sm" asChild>
              <Link to={`/business/routes/${detail.group.id}`}>
                <Route className="h-4 w-4" />
                Open Route Planner
              </Link>
            </Button>
            <Button
              variant="destructive"
              size="sm"
              onClick={() => setConfirmMode('reject')}
            >
              <XCircle className="h-4 w-4" />
              Reject
            </Button>
            <Button
              size="sm"
              disabled={detail.businessApproved}
              onClick={() => setConfirmMode('accept')}
            >
              <CheckCircle2 className="h-4 w-4" />
              {detail.businessApproved ? 'Approved by Business' : 'Approve Proposal'}
            </Button>
          </div>
        }
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Demo Proposal Review: Cargo capacity fit, route sequence, and cost
          savings are illustrative sample outputs.
        </span>
      </Alert>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-base">Participating Businesses &amp; Shipments</CardTitle>
          <div className="flex items-center gap-2">
            <StatusBadge status={detail.group.status} />
            {detail.transporterAccepted && (
              <Badge variant="success">Transporter Accepted</Badge>
            )}
          </div>
        </CardHeader>
        <CardContent className="grid gap-3 sm:grid-cols-2">
          {detail.shipments.map((s) => (
            <div
              key={s.id}
              className="rounded-lg border border-border-subtle bg-canvas p-4 text-xs"
            >
              <div className="flex items-center justify-between">
                <span className="font-semibold text-navy">{s.referenceCode}</span>
                <span className="font-medium text-ink-primary">{s.businessName}</span>
              </div>
              <p className="mt-1 text-ink-secondary">{s.cargo.description}</p>
              <p className="mt-1 text-ink-secondary">
                {s.pickupLocation.town} → {s.dropLocation.town} · {s.cargo.weightKg} kg
              </p>
            </div>
          ))}
        </CardContent>
      </Card>

      <VehicleCargoBayVisualizer
        vehicle={detail.suggestedVehicle}
        shipments={detail.shipments}
      />

      <CostAllocationVisualizer
        allocations={detail.allocations}
        assumptions={detail.assumptions}
      />

      <ConfirmDialog
        open={confirmMode !== null}
        onOpenChange={(open) => !open && setConfirmMode(null)}
        title={
          confirmMode === 'accept'
            ? 'Approve Pooling Proposal?'
            : 'Reject Pooling Proposal?'
        }
        description={
          confirmMode === 'accept'
            ? `Confirm your business participation in ${detail.group.code} and notify the assigned transporter.`
            : `Decline ${detail.group.code} and return your shipment to the unmatched pool.`
        }
        confirmLabel={confirmMode === 'accept' ? 'Approve Proposal' : 'Reject Proposal'}
        destructive={confirmMode === 'reject'}
        onConfirm={() => {
          approveProposal.mutate({
            poolId: detail.group.id,
            actor: 'business',
            approved: confirmMode === 'accept',
          });
        }}
      />
    </div>
  );
}
