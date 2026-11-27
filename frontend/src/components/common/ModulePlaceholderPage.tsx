import { ArrowLeft, Construction } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { PageHeader } from './PageHeader';

export function ModulePlaceholderPage({
  title,
  description,
  dashboardPath,
  plannedStage,
}: {
  title: string;
  description: string;
  dashboardPath: string;
  plannedStage: string;
}) {
  return (
    <div className="space-y-6">
      <PageHeader
        title={title}
        description={description}
        actions={
          <Button variant="outline" size="sm" asChild>
            <Link to={dashboardPath}>
              <ArrowLeft className="h-4 w-4" />
              Back to Dashboard
            </Link>
          </Button>
        }
      />

      <Card>
        <CardHeader className="flex flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-navy-subtle text-navy">
              <Construction className="h-4 w-4" />
            </div>
            <div>
              <CardTitle>Module Scheduled for Upcoming Development</CardTitle>
              <p className="text-xs text-ink-secondary">
                {plannedStage} · Foundation route active for navigation verification
              </p>
            </div>
          </div>
          <Badge variant="navy">Task 01 Shell</Badge>
        </CardHeader>
        <CardContent className="space-y-3 text-sm text-ink-secondary">
          <p>
            This route is wired into the role-based navigation and route guard
            architecture. Detailed workflows, interactive forms, and FastAPI
            service integrations for <strong className="text-ink-primary">{title}</strong>{' '}
            will be implemented in a dedicated upcoming task.
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
