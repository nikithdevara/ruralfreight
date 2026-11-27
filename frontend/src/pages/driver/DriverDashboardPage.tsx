import { ClipboardCheck, Clock, History, Info, MapPin, Navigation, PackageCheck, Truck, User } from 'lucide-react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/common/PageHeader';
import { StatCard } from '@/components/common/StatCard';
import { Alert } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useRoleDashboard } from '@/hooks/useRoleDashboard';

const KPI_ICONS = [MapPin, Navigation, PackageCheck, Clock];

const QUICK_ACTIONS = [
  { label: 'Trips', to: '/driver/trips', icon: Truck },
  { label: 'Navigate', to: '/driver/navigation/trip-01', icon: Navigation },
  { label: 'Checklist', to: '/driver/trips/trip-01', icon: ClipboardCheck },
  { label: 'History', to: '/driver/history', icon: History },
];

export function DriverDashboardPage() {
  const { data, isLoading } = useRoleDashboard('driver');
  const summary = data?.data;

  return (
    <div className="space-y-5">
      <PageHeader
        title="Hello, Venkatesh"
        description="AP-07-TX-4821 · Tenali–Guntur–Vijayawada Corridor"
        actions={
          <Button size="sm" asChild>
            <Link to="/driver/navigation/trip-01">
              <Navigation className="h-4 w-4" />
              Open Navigation
            </Link>
          </Button>
        }
      />

      {/* Mobile-first Current Trip Banner (#10 Reference) */}
      <Card className="border-navy bg-navy text-white">
        <CardContent className="space-y-3 p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-white/75">Current Trip (Demo)</span>
            <Badge variant="teal">TRIP-AP-108</Badge>
          </div>
          <div className="flex items-center justify-between text-base font-semibold">
            <span>Tenali Mandi</span>
            <span className="text-xs text-white/60">→ Guntur →</span>
            <span>Vijayawada Hub</span>
          </div>
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/15">
            <div className="h-full w-1/3 rounded-full bg-teal" />
          </div>
          <div className="flex items-center justify-between text-xs text-white/80">
            <span>3 ordered stops · 970 kg</span>
            <Link to="/driver/trips/trip-01" className="font-semibold text-teal underline">
              Start Stop Checklist →
            </Link>
          </div>
        </CardContent>
      </Card>

      {/* 4 Quick Actions Grid (#10 Reference) */}
      <div className="grid grid-cols-4 gap-2.5">
        {QUICK_ACTIONS.map((act) => {
          const Icon = act.icon;
          return (
            <Link
              key={act.to}
              to={act.to}
              className="flex flex-col items-center justify-center gap-1.5 rounded-xl border border-border-subtle bg-surface p-3 text-center hover:bg-canvas"
            >
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-subtle text-blue">
                <Icon className="h-4 w-4" />
              </div>
              <span className="text-[11px] font-semibold text-ink-primary">
                {act.label}
              </span>
            </Link>
          );
        })}
      </div>

      {summary && (
        <Alert variant="info">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
          <span className="text-xs leading-relaxed">{summary.disclaimer}</span>
        </Alert>
      )}

      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {isLoading
          ? Array.from({ length: 4 }).map((_, idx) => (
              <Card key={idx} className="h-24 animate-pulse bg-surface" />
            ))
          : summary?.kpis.map((kpi, idx) => (
              <StatCard
                key={kpi.id}
                label={kpi.label}
                value={kpi.value}
                helperText={kpi.helperText}
                tone={kpi.tone}
                icon={KPI_ICONS[idx]}
              />
            ))}
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <div>
            <CardTitle className="text-sm">Ordered Stop Sequence (Demo)</CardTitle>
            <p className="text-xs text-ink-secondary">
              Today&apos;s pickup &amp; delivery checkpoints
            </p>
          </div>
          <Button variant="outline" size="sm" asChild>
            <Link to="/driver/profile">
              <User className="h-3.5 w-3.5" />
              Profile
            </Link>
          </Button>
        </CardHeader>
        <CardContent className="space-y-3">
          {summary?.sampleStops.map((stop) => (
            <div
              key={stop.seq}
              className="flex items-center justify-between rounded-lg border border-border-subtle bg-canvas px-4 py-3"
            >
              <div className="flex items-center gap-3">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-navy text-xs font-semibold text-white">
                  {stop.seq}
                </span>
                <div>
                  <p className="text-sm font-medium text-ink-primary">{stop.town}</p>
                  <p className="text-xs text-ink-secondary">Window: {stop.window}</p>
                </div>
              </div>
              <Badge variant={stop.type === 'Pickup' ? 'blue' : 'teal'}>
                {stop.type}
              </Badge>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
