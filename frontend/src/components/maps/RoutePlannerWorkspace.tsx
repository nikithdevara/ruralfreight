import { useEffect, useState } from 'react';
import L from 'leaflet';
import { ArrowDown, ArrowUp, Clock, Download, MapPin, Sparkles, X } from 'lucide-react';
import { MapContainer, Marker, Polyline, Popup, TileLayer } from 'react-leaflet';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import {
  useReorderRouteStops,
  useRoutePlan,
  useSimulateOptimizeRoute,
  useUpdateRouteStop,
} from '@/hooks/useRoutePlanner';
import { cn, formatDistanceKm } from '@/lib/utils';
import type { EditableStopMeta } from '@/services/routeService';
import type { RouteStop } from '@/types';

function createStopPinIcon(
  seq: number,
  stopType: RouteStop['stopType'],
  selected: boolean,
) {
  const bg = stopType === 'pickup' ? '#2878C8' : '#13A89E';
  const ring = selected ? '0 0 0 4px rgba(23,50,77,0.28)' : '0 2px 6px rgba(0,0,0,0.25)';
  return L.divIcon({
    className: 'rf-stop-pin',
    html: `<div style="width:28px;height:28px;border-radius:9999px;background:${bg};color:#fff;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:700;border:2px solid #fff;box-shadow:${ring};">${seq}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  });
}

export function RoutePlannerWorkspace({ routeId = 'pool-01' }: { routeId?: string }) {
  const { data, isLoading } = useRoutePlan(routeId);
  const updateStop = useUpdateRouteStop(routeId);
  const reorderStops = useReorderRouteStops(routeId);
  const simulateOptimize = useSimulateOptimizeRoute(routeId);

  const [selectedStopId, setSelectedStopId] = useState<string | null>(null);
  const [editArrival, setEditArrival] = useState('');
  const [editServiceMin, setEditServiceMin] = useState(15);
  const [editNotes, setEditNotes] = useState('');
  const [editMeta, setEditMeta] = useState<EditableStopMeta>({
    priority: 'auto',
    parkingSide: 'any',
  });

  const planned = data?.data;
  const stops = planned?.route.stops ?? [];
  const selectedStop = stops.find((s) => s.id === selectedStopId) ?? null;

  useEffect(() => {
    if (!selectedStop || !planned) return;
    setEditArrival(selectedStop.scheduledArrival);
    setEditServiceMin(selectedStop.serviceMinutes);
    setEditNotes(selectedStop.notes ?? '');
    setEditMeta(
      planned.stopMeta[selectedStop.id] ?? { priority: 'auto', parkingSide: 'any' },
    );
  }, [selectedStop, planned]);

  const handleSaveStop = () => {
    if (!selectedStop) return;
    updateStop.mutate({
      stopId: selectedStop.id,
      patch: {
        scheduledArrival: editArrival,
        serviceMinutes: Number(editServiceMin),
        notes: editNotes,
        meta: editMeta,
      },
    });
  };

  const handleExportJson = () => {
    if (!planned) return;
    const blob = new Blob([JSON.stringify(planned.route, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${planned.route.code.toLowerCase()}-demo.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (isLoading || !planned) {
    return <div className="h-[560px] animate-pulse rounded-xl bg-surface" />;
  }

  const polylinePositions = stops.map(
    (s) => [s.location.coordinates.lat, s.location.coordinates.lng] as [number, number],
  );
  const mapCenter: [number, number] = polylinePositions[1] ?? [16.38, 80.54];

  return (
    <div className="grid overflow-hidden rounded-xl border border-border-subtle bg-surface lg:grid-cols-12">
      {/* Left Rail: Route Summary & Ordered Stops (Routerra-inspired) */}
      <div className="flex flex-col border-b border-border-subtle lg:col-span-4 lg:border-r lg:border-b-0">
        <div className="border-b border-border-subtle p-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-ink-primary">
              {planned.route.code}
            </h2>
            <Badge variant="teal">Demo Plan</Badge>
          </div>
          <p className="mt-1 text-xs text-ink-secondary">
            {planned.route.corridorLabel}
          </p>
          <div className="mt-3 flex flex-wrap gap-3 text-xs text-ink-secondary tabular-nums">
            <span>{stops.length} stops</span>
            <span>·</span>
            <span>{formatDistanceKm(planned.route.totalDistanceKm)}</span>
            <span>·</span>
            <span>{planned.route.estimatedDurationMinutes} min</span>
          </div>
        </div>

        <div className="max-h-[430px] flex-1 space-y-2 overflow-y-auto p-3">
          {stops.map((stop, idx) => {
            const isSelected = stop.id === selectedStopId;
            return (
              <div
                key={stop.id}
                onClick={() => setSelectedStopId(stop.id)}
                className={cn(
                  'cursor-pointer rounded-lg border p-3 transition-colors',
                  isSelected
                    ? 'border-blue bg-blue-subtle/40'
                    : 'border-border-subtle bg-canvas hover:bg-surface',
                )}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-start gap-2.5">
                    <span
                      className={cn(
                        'flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-bold text-white',
                        stop.stopType === 'pickup' ? 'bg-blue' : 'bg-teal',
                      )}
                    >
                      {stop.sequenceOrder}
                    </span>
                    <div>
                      <div className="flex items-center gap-1.5">
                        <span className="text-xs font-semibold text-ink-primary">
                          {stop.location.label}
                        </span>
                      </div>
                      <p className="text-[11px] text-ink-secondary">
                        {stop.stopType === 'pickup' ? 'Pickup' : 'Delivery'} ·{' '}
                        {stop.scheduledArrival} ({stop.serviceMinutes}m)
                      </p>
                    </div>
                  </div>

                  <div
                    className="flex items-center gap-1"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <button
                      type="button"
                      aria-label="Move stop up"
                      disabled={idx === 0}
                      onClick={() =>
                        reorderStops.mutate({ fromIndex: idx, toIndex: idx - 1 })
                      }
                      className="rounded p-1 text-ink-secondary hover:bg-surface disabled:opacity-30"
                    >
                      <ArrowUp className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      aria-label="Move stop down"
                      disabled={idx === stops.length - 1}
                      onClick={() =>
                        reorderStops.mutate({ fromIndex: idx, toIndex: idx + 1 })
                      }
                      className="rounded p-1 text-ink-secondary hover:bg-surface disabled:opacity-30"
                    >
                      <ArrowDown className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
                {stop.notes && (
                  <p className="mt-1.5 pl-8 text-[11px] text-ink-secondary">
                    {stop.notes}
                  </p>
                )}
              </div>
            );
          })}
        </div>

        <div className="flex items-center gap-2 border-t border-border-subtle p-3">
          <Button
            variant="outline"
            size="sm"
            onClick={handleExportJson}
            className="flex-1"
          >
            <Download className="h-3.5 w-3.5" />
            Export
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => simulateOptimize.mutate()}
            className="flex-1"
          >
            <Sparkles className="h-3.5 w-3.5" />
            Refine (Demo)
          </Button>
          <Button
            size="sm"
            onClick={() => stops[0] && setSelectedStopId(stops[0].id)}
            className="flex-1"
          >
            Start Route
          </Button>
        </div>
      </div>

      {/* Right Workspace: Optional Edit Stop Drawer + Interactive Leaflet Map */}
      <div className="relative min-h-[460px] lg:col-span-8">
        {selectedStop && (
          <div className="z-[450] w-full border-b border-border-subtle bg-surface p-4 lg:absolute lg:top-3 lg:left-3 lg:w-80 lg:rounded-xl lg:border lg:shadow-lg">
            <div className="mb-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <MapPin className="h-4 w-4 text-blue" />
                <span className="text-sm font-semibold text-ink-primary">
                  Edit Stop #{selectedStop.sequenceOrder}
                </span>
              </div>
              <button
                type="button"
                aria-label="Close stop editor"
                onClick={() => setSelectedStopId(null)}
                className="rounded p-1 text-ink-secondary hover:bg-canvas"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <p className="font-medium text-ink-primary">
                  {selectedStop.location.label}
                </p>
                <p className="text-[11px] text-ink-secondary">
                  {selectedStop.location.addressLine}, {selectedStop.location.town}
                </p>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="space-y-1">
                  <Label htmlFor="stop-arr">Arrival</Label>
                  <Input
                    id="stop-arr"
                    value={editArrival}
                    onChange={(e) => setEditArrival(e.target.value)}
                    className="h-8 text-xs"
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="stop-svc">Service (min)</Label>
                  <Input
                    id="stop-svc"
                    type="number"
                    value={editServiceMin}
                    onChange={(e) => setEditServiceMin(Number(e.target.value))}
                    className="h-8 text-xs"
                  />
                </div>
              </div>

              <div className="space-y-1">
                <Label>Arrival Priority</Label>
                <div className="grid grid-cols-3 gap-1">
                  {(['earliest', 'auto', 'latest'] as const).map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => setEditMeta((m) => ({ ...m, priority: p }))}
                      className={cn(
                        'rounded border px-2 py-1 text-[11px] font-medium capitalize',
                        editMeta.priority === p
                          ? 'border-navy bg-navy text-white'
                          : 'border-border-subtle bg-canvas text-ink-secondary',
                      )}
                    >
                      {p}
                    </button>
                  ))}
                </div>
              </div>

              <div className="space-y-1">
                <Label htmlFor="stop-notes">Notes</Label>
                <Textarea
                  id="stop-notes"
                  value={editNotes}
                  onChange={(e) => setEditNotes(e.target.value)}
                  className="min-h-16 text-xs"
                />
              </div>

              <Button size="sm" onClick={handleSaveStop} className="w-full">
                <Clock className="h-3.5 w-3.5" />
                Save Stop Changes
              </Button>
            </div>
          </div>
        )}

        <MapContainer
          center={mapCenter}
          zoom={10}
          className="h-[460px] w-full lg:h-full"
          scrollWheelZoom
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <Polyline
            positions={polylinePositions}
            pathOptions={{ color: '#17324D', weight: 4, opacity: 0.85 }}
          />
          {stops.map((stop) => (
            <Marker
              key={stop.id}
              position={[
                stop.location.coordinates.lat,
                stop.location.coordinates.lng,
              ]}
              icon={createStopPinIcon(
                stop.sequenceOrder,
                stop.stopType,
                stop.id === selectedStopId,
              )}
              eventHandlers={{
                click: () => setSelectedStopId(stop.id),
              }}
            >
              <Popup>
                <div className="text-xs">
                  <p className="font-semibold">
                    #{stop.sequenceOrder} · {stop.location.label}
                  </p>
                  <p>
                    {stop.stopType === 'pickup' ? 'Pickup' : 'Delivery'} ·{' '}
                    {stop.scheduledArrival}
                  </p>
                </div>
              </Popup>
            </Marker>
          ))}
        </MapContainer>
      </div>
    </div>
  );
}
