import { ArrowRight, MapPin, Truck } from 'lucide-react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { useDriverTrips } from '@/hooks/useDriverTrips';
import { formatDistanceKm, formatWeightKg } from '@/lib/utils';

export function DriverTripsPage() {
  const { data, isLoading } = useDriverTrips();
  const trips = data?.data ?? [];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Assigned Trips"
        description="Tap a trip to view ordered stops and confirm pickups or deliveries."
      />

      {isLoading ? (
        <div className="h-40 animate-pulse rounded-lg bg-surface" />
      ) : (
        <div className="space-y-3">
          {trips.map((trip) => (
            <Card key={trip.id}>
              <CardContent className="space-y-4 p-4 sm:p-5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-semibold text-navy">
                        {trip.code}
                      </span>
                      <StatusBadge status={trip.status} />
                    </div>
                    <p className="mt-1 text-xs text-ink-secondary">
                      {trip.corridorLabel}
                    </p>
                  </div>
                  <span className="text-xs font-medium text-ink-secondary">
                    {trip.scheduledDate}
                  </span>
                </div>

                <div className="grid grid-cols-3 gap-2 rounded-lg border border-border-subtle bg-canvas p-3 text-xs">
                  <div className="flex items-center gap-1.5">
                    <Truck className="h-3.5 w-3.5 text-navy" />
                    <span className="font-medium truncate">{trip.vehicleNumber}</span>
                  </div>
                  <div className="flex items-center gap-1.5 tabular-nums">
                    <MapPin className="h-3.5 w-3.5 text-blue" />
                    <span>{formatDistanceKm(trip.totalDistanceKm)}</span>
                  </div>
                  <div className="text-right font-semibold tabular-nums">
                    {formatWeightKg(trip.totalWeightKg)}
                  </div>
                </div>

                <Button size="sm" asChild className="w-full justify-between sm:w-auto">
                  <Link to={`/driver/trips/${trip.id}`}>
                    Open Stop Checklist ({trip.stops.length} stops)
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
