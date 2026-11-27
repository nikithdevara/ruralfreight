import { Info, Truck, User } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { StatusTimeline, type TimelineStep } from '@/components/common/StatusTimeline';
import { RoutePlannerWorkspace } from '@/components/maps/RoutePlannerWorkspace';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useShipment } from '@/hooks/useShipments';

export function TrackingPage() {
  const { id } = useParams();
  const { data } = useShipment(id ?? 'shp-101');
  const shipment = data?.data;

  const steps: TimelineStep[] = [
    {
      id: '1',
      label: 'Booking Confirmed',
      timestamp: '06:30 AM',
      detail: 'Pooled into POOL-AP-108',
      state: 'completed',
    },
    {
      id: '2',
      label: 'Vehicle Dispatched',
      timestamp: '07:05 AM',
      detail: 'AP-07-TX-4821 · Tata Ace Gold',
      state: 'completed',
    },
    {
      id: '3',
      label: 'Pickup & Corridor Transit',
      timestamp: '08:15 AM',
      detail: 'En route via Guntur–Mangalagiri–Vijayawada',
      state: 'current',
    },
    {
      id: '4',
      label: 'Delivery Confirmation',
      detail: 'Awaiting Autonagar Hub handoff',
      state: 'upcoming',
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Shipment Tracking${shipment ? ` — ${shipment.referenceCode}` : ''}`}
        description="Assigned transporter, driver readiness, milestone timeline, and route map."
        actions={
          <Button variant="outline" size="sm" asChild>
            <Link to="/business/bookings">Back to Bookings</Link>
          </Button>
        }
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Demo Tracking View: Timeline milestones and map positions are
          illustrative prototype data—not live GPS telemetry.
        </span>
      </Alert>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="text-sm">Assigned Fleet &amp; Driver</CardTitle>
              <StatusBadge status={shipment?.status ?? 'in_transit'} />
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <div className="flex items-center gap-2.5 rounded-md border border-border-subtle bg-canvas p-3">
                <Truck className="h-4 w-4 text-navy" />
                <div>
                  <p className="font-semibold text-ink-primary">
                    AP-07-TX-4821 · Tata Ace Gold
                  </p>
                  <p className="text-ink-secondary">Krishna Valley Fleet Operators</p>
                </div>
              </div>
              <div className="flex items-center gap-2.5 rounded-md border border-border-subtle bg-canvas p-3">
                <User className="h-4 w-4 text-blue" />
                <div>
                  <p className="font-semibold text-ink-primary">Venkatesh Babu</p>
                  <p className="text-ink-secondary">+91 97012 77889</p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Delivery Milestones</CardTitle>
            </CardHeader>
            <CardContent>
              <StatusTimeline steps={steps} />
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-8">
          <RoutePlannerWorkspace routeId="pool-01" />
        </div>
      </div>
    </div>
  );
}
