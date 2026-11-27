import { Info } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { RoutePlannerWorkspace } from '@/components/maps/RoutePlannerWorkspace';
import { Alert } from '@/components/ui/alert';

export function AdminLiveMonitoringPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Live Corridor Monitoring"
        description="Regional shipment corridors and active vehicle stop sequences."
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Demo Telemetry: Locations and route sequences use sample coordinates
          until live FastAPI + PostGIS tracking is connected.
        </span>
      </Alert>

      <RoutePlannerWorkspace routeId="pool-01" />
    </div>
  );
}
