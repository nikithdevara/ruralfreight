import { useState } from 'react';
import { Plus, Search, Truck } from 'lucide-react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { StatusBadge } from '@/components/common/StatusBadge';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Select } from '@/components/ui/select';
import { useUpdateVehicleStatus, useVehicles } from '@/hooks/useVehicles';
import { formatWeightKg } from '@/lib/utils';
import type { VehicleStatus } from '@/types';

export function VehiclesPage() {
  const { data, isLoading } = useVehicles();
  const updateStatus = useUpdateVehicleStatus();
  const [search, setSearch] = useState('');

  const vehicles = (data?.data ?? []).filter((v) => {
    const q = search.trim().toLowerCase();
    return (
      !q ||
      v.registrationNumber.toLowerCase().includes(q) ||
      v.modelName.toLowerCase().includes(q) ||
      v.baseTown.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Vehicles"
        description="Manage commercial fleet units, deck capacities, and corridor availability."
        actions={
          <Button size="sm" asChild>
            <Link to="/transporter/vehicles/new">
              <Plus className="h-4 w-4" />
              Add Vehicle
            </Link>
          </Button>
        }
      />

      <div className="relative max-w-sm">
        <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-ink-muted" />
        <Input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search registration, model, or town..."
          className="pl-9"
        />
      </div>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-3">
          {Array.from({ length: 3 }).map((_, idx) => (
            <Card key={idx} className="h-48 animate-pulse" />
          ))}
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {vehicles.map((v) => (
            <Card key={v.id}>
              <CardContent className="space-y-4 p-5">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-navy-subtle text-navy">
                      <Truck className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-ink-primary">
                        {v.registrationNumber}
                      </p>
                      <p className="text-xs text-ink-secondary">{v.modelName}</p>
                    </div>
                  </div>
                  <StatusBadge status={v.status} />
                </div>

                <div className="grid grid-cols-3 gap-2 rounded-lg border border-border-subtle bg-canvas p-3 text-xs">
                  <div>
                    <p className="text-ink-secondary">Max Weight</p>
                    <p className="font-semibold tabular-nums">
                      {formatWeightKg(v.capacity.maxWeightKg)}
                    </p>
                  </div>
                  <div>
                    <p className="text-ink-secondary">Volume</p>
                    <p className="font-semibold tabular-nums">
                      {v.capacity.maxVolumeCubicM} m³
                    </p>
                  </div>
                  <div>
                    <p className="text-ink-secondary">Body</p>
                    <Badge variant="neutral" className="mt-0.5">
                      {v.capacity.isCovered ? 'Covered' : 'Open'}
                    </Badge>
                  </div>
                </div>

                <div className="flex items-center justify-between gap-3 pt-1">
                  <span className="text-xs text-ink-secondary">
                    Base: <strong className="text-ink-primary">{v.baseTown}</strong>
                  </span>
                  <Select
                    aria-label={`Change status for ${v.registrationNumber}`}
                    value={v.status}
                    onChange={(e) =>
                      updateStatus.mutate({
                        id: v.id,
                        status: e.target.value as VehicleStatus,
                      })
                    }
                    className="h-8 w-36 text-xs"
                  >
                    <option value="available">Available</option>
                    <option value="assigned">Assigned</option>
                    <option value="in_transit">In Transit</option>
                    <option value="maintenance">Maintenance</option>
                    <option value="offline">Offline</option>
                  </Select>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
