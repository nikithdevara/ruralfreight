import { ArrowLeft, Info } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { RoutePlannerWorkspace } from '@/components/maps/RoutePlannerWorkspace';
import { Alert } from '@/components/ui/alert';
import { Button } from '@/components/ui/button';

export function OptimizedRoutePage() {
  const { id } = useParams();

  return (
    <div className="space-y-5">
      <PageHeader
        title="Intelligent Route Planner"
        description="Inspect and adjust ordered pickup and delivery stops across participating businesses."
        actions={
          <div className="flex gap-2">
            <Button variant="outline" size="sm" asChild>
              <Link to={`/business/cost-comparison/${id ?? 'pool-01'}`}>
                Cost Comparison
              </Link>
            </Button>
            <Button variant="outline" size="sm" asChild>
              <Link to={`/business/pooling/${id ?? 'pool-01'}`}>
                <ArrowLeft className="h-4 w-4" />
                Back to Proposal
              </Link>
            </Button>
          </div>
        }
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Demo Route Workspace: Click any stop pin or card to edit arrival times,
          service duration, and notes, or reorder stops. Map tiles via
          OpenStreetMap; route sequence uses sample demo coordinates.
        </span>
      </Alert>

      <RoutePlannerWorkspace routeId={id ?? 'pool-01'} />
    </div>
  );
}
