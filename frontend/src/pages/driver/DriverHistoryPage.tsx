import { History } from 'lucide-react';
import { EmptyState } from '@/components/common/EmptyState';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Card, CardContent } from '@/components/ui/card';
import { useDriverTrips } from '@/hooks/useDriverTrips';

export function DriverHistoryPage() {
  const { data } = useDriverTrips();
  const completed = (data?.data ?? []).filter((t) => t.status === 'completed');

  return (
    <div className="space-y-5">
      <PageHeader
        title="Trip History"
        description="Completed corridor runs and delivery confirmations."
      />

      {completed.length === 0 ? (
        <EmptyState
          icon={History}
          title="No completed trips yet"
          description="Complete all stops on your active trip to see it recorded here."
        />
      ) : (
        <div className="space-y-3">
          {completed.map((trip) => (
            <Card key={trip.id}>
              <CardContent className="flex items-center justify-between p-4">
                <div>
                  <p className="text-sm font-semibold text-ink-primary">{trip.code}</p>
                  <p className="text-xs text-ink-secondary">{trip.corridorLabel}</p>
                </div>
                <StatusBadge status={trip.status} />
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
