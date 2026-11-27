import { useState } from 'react';
import { ArrowLeft, Ban, Layers, MapPin, Package } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { ConfirmDialog } from '@/components/common/ConfirmDialog';
import { EmptyState } from '@/components/common/EmptyState';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { StatusTimeline, type TimelineStep } from '@/components/common/StatusTimeline';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useShipment, useUpdateShipmentStatus } from '@/hooks/useShipments';
import { formatInr, formatWeightKg } from '@/lib/utils';

export function ShipmentDetailsPage() {
  const { id } = useParams();
  const { data, isLoading } = useShipment(id);
  const updateStatus = useUpdateShipmentStatus();
  const [confirmCancel, setConfirmCancel] = useState(false);

  const shipment = data?.data;

  if (isLoading) {
    return <div className="h-64 animate-pulse rounded-lg bg-surface" />;
  }

  if (!shipment) {
    return (
      <EmptyState
        icon={Package}
        title="Shipment Not Found"
        description="This shipment reference could not be located in the current workspace."
        action={
          <Button size="sm" asChild>
            <Link to="/business/shipments">Back to My Shipments</Link>
          </Button>
        }
      />
    );
  }

  const timeline: TimelineStep[] = [
    {
      id: 'sub',
      label: 'Shipment Submitted',
      timestamp: shipment.createdAt.slice(0, 10),
      detail: `${shipment.cargo.packageCount} ${shipment.cargo.packageUnit} registered`,
      state: 'completed',
    },
    {
      id: 'match',
      label: 'Corridor Compatibility Check',
      detail: shipment.poolingGroupId
        ? `Matched to ${shipment.poolingGroupId} (Demo)`
        : 'Evaluating nearby corridor loads',
      state:
        shipment.status === 'submitted'
          ? 'current'
          : shipment.status === 'cancelled'
            ? 'upcoming'
            : 'completed',
    },
    {
      id: 'transit',
      label: 'Pickup & Transit',
      detail: `${shipment.pickupLocation.town} → ${shipment.dropLocation.town}`,
      state:
        shipment.status === 'in_transit'
          ? 'current'
          : shipment.status === 'delivered'
            ? 'completed'
            : 'upcoming',
    },
    {
      id: 'done',
      label: 'Delivered',
      state: shipment.status === 'delivered' ? 'completed' : 'upcoming',
    },
  ];

  const canCancel =
    shipment.status !== 'cancelled' && shipment.status !== 'delivered';

  return (
    <div className="space-y-6">
      <PageHeader
        title={shipment.referenceCode}
        description={shipment.cargo.description}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="outline" size="sm" asChild>
              <Link to="/business/shipments">
                <ArrowLeft className="h-4 w-4" />
                Back
              </Link>
            </Button>
            {shipment.poolingGroupId && (
              <Button variant="secondary" size="sm" asChild>
                <Link to={`/business/pooling/${shipment.poolingGroupId}`}>
                  <Layers className="h-4 w-4" />
                  View Pool Proposal
                </Link>
              </Button>
            )}
            {canCancel && (
              <Button
                variant="destructive"
                size="sm"
                onClick={() => setConfirmCancel(true)}
              >
                <Ban className="h-4 w-4" />
                Cancel Shipment
              </Button>
            )}
          </div>
        }
      />

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-8">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-base">Route &amp; Cargo Summary</CardTitle>
              <StatusBadge status={shipment.status} />
            </CardHeader>
            <CardContent className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-lg border border-border-subtle bg-canvas p-4">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-blue">
                  <MapPin className="h-3.5 w-3.5" />
                  Pickup Location
                </div>
                <p className="mt-1 text-sm font-semibold text-ink-primary">
                  {shipment.pickupLocation.label}
                </p>
                <p className="text-xs text-ink-secondary">
                  {shipment.pickupLocation.addressLine}, {shipment.pickupLocation.town}
                </p>
              </div>
              <div className="rounded-lg border border-border-subtle bg-canvas p-4">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-teal">
                  <MapPin className="h-3.5 w-3.5" />
                  Delivery Location
                </div>
                <p className="mt-1 text-sm font-semibold text-ink-primary">
                  {shipment.dropLocation.label}
                </p>
                <p className="text-xs text-ink-secondary">
                  {shipment.dropLocation.addressLine}, {shipment.dropLocation.town}
                </p>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Cargo Specifications &amp; Cost</CardTitle>
            </CardHeader>
            <CardContent className="grid gap-4 text-xs sm:grid-cols-4">
              <div>
                <p className="text-ink-secondary">Weight</p>
                <p className="mt-0.5 text-sm font-semibold tabular-nums">
                  {formatWeightKg(shipment.cargo.weightKg)}
                </p>
              </div>
              <div>
                <p className="text-ink-secondary">Volume</p>
                <p className="mt-0.5 text-sm font-semibold tabular-nums">
                  {shipment.cargo.volumeCubicM} m³
                </p>
              </div>
              <div>
                <p className="text-ink-secondary">Packages</p>
                <p className="mt-0.5 text-sm font-semibold tabular-nums">
                  {shipment.cargo.packageCount} {shipment.cargo.packageUnit}
                </p>
              </div>
              <div>
                <p className="text-ink-secondary">Est. Solo Baseline</p>
                <p className="mt-0.5 text-sm font-semibold tabular-nums">
                  {formatInr(shipment.estimatedSoloCostInr)}
                </p>
              </div>
            </CardContent>
          </Card>
        </div>

        <Card className="lg:col-span-4">
          <CardHeader>
            <CardTitle className="text-base">Shipment Timeline</CardTitle>
          </CardHeader>
          <CardContent>
            <StatusTimeline steps={timeline} />
          </CardContent>
        </Card>
      </div>

      <ConfirmDialog
        open={confirmCancel}
        onOpenChange={setConfirmCancel}
        title="Cancel this shipment?"
        description={`This will mark ${shipment.referenceCode} as cancelled in the prototype workspace.`}
        confirmLabel="Cancel Shipment"
        destructive
        onConfirm={() => {
          updateStatus.mutate({ id: shipment.id, status: 'cancelled' });
        }}
      />
    </div>
  );
}
