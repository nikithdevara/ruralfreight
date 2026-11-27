import { useState } from 'react';
import {
  ArrowRight,
  Building2,
  CheckCircle2,
  Layers,
  MapPin,
  Navigation,
  ReceiptIndianRupee,
  ShieldCheck,
  TrendingUp,
  Truck,
} from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Select } from '@/components/ui/select';
import { ROLE_HOME_PATHS } from '@/data/mockUsers';
import { useAuthStore } from '@/stores/useAuthStore';
import type { UserRole } from '@/types';

const BENEFITS = [
  {
    title: 'Intelligent Shipment Pooling',
    description:
      'Matches compatible micro-loads heading along overlapping rural and semi-urban corridors.',
    icon: Layers,
  },
  {
    title: 'Vehicle Capacity Optimization',
    description:
      'Checks payload weight, cubic volume, and covered-body constraints before assigning LCVs.',
    icon: Truck,
  },
  {
    title: 'Multi-Stop Route Optimization',
    description:
      'Orders pickup and delivery stops across mandi yards and town hubs to minimize empty miles.',
    icon: MapPin,
  },
  {
    title: 'Transparent Shared Costing',
    description:
      'Compares solo transport baselines against allocated pooled shares so every business sees why it saves.',
    icon: ReceiptIndianRupee,
  },
];

const SEGMENTS: Array<{
  role: UserRole;
  title: string;
  description: string;
  icon: typeof Building2;
}> = [
  {
    role: 'business',
    title: 'Small Businesses & Traders',
    description:
      'Rice mills, spice traders, handloom collectives, and agri-input dealers shipping partial loads.',
    icon: Building2,
  },
  {
    role: 'transporter',
    title: 'Local Fleet & LCV Owners',
    description:
      'Tata Ace, Bolero Pickup, and Eicher operators looking to fill unused deck capacity.',
    icon: Truck,
  },
  {
    role: 'driver',
    title: 'Delivery Drivers',
    description:
      'Mobile-first stop checklists, pickup confirmations, and delivery proof workflows.',
    icon: Navigation,
  },
  {
    role: 'admin',
    title: 'Corridor Operations',
    description:
      'Network coordinators monitoring pooling health, verification, and regional corridors.',
    icon: ShieldCheck,
  },
];

export function LandingPage() {
  const navigate = useNavigate();
  const signInAsMockRole = useAuthStore((s) => s.signInAsMockRole);
  const [origin, setOrigin] = useState('Guntur');
  const [destination, setDestination] = useState('Vijayawada');
  const [loadingDate, setLoadingDate] = useState('2026-11-29');

  const handleQuickPortal = (role: UserRole) => {
    signInAsMockRole(role);
    navigate(ROLE_HOME_PATHS[role]);
  };

  return (
    <div className="space-y-16 py-10 sm:py-14">
      {/* Hero combining Fleetly (#9), Tradeshipping (#8), and Dockwise (#5) */}
      <section className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="grid items-center gap-10 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-border-subtle bg-surface px-3 py-1 text-xs font-medium text-ink-secondary">
              <span className="h-2 w-2 rounded-full bg-teal" />
              One network. Shared capacity. Smarter logistics.
            </div>
            <h1 className="text-4xl font-bold tracking-tight text-navy sm:text-5xl lg:text-[54px] lg:leading-[1.06]">
              Move Together.
              <br />
              <span className="text-blue">Pay Smarter.</span>
            </h1>
            <p className="max-w-xl text-base leading-relaxed text-ink-secondary">
              RuralFreight connects semi-urban and rural businesses with local
              transporters who have available vehicle capacity—pooling
              compatible shipments, optimizing multi-stop routes, and allocating
              shared costs transparently.
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <Button size="lg" asChild>
                <Link to="/register">
                  Get Started
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
              <Button variant="outline" size="lg" asChild>
                <Link to="/how-it-works">How It Works</Link>
              </Button>
            </div>

            {/* Dockwise-style reliability & network callouts */}
            <div className="grid max-w-lg grid-cols-3 gap-3 pt-2">
              <div className="rounded-xl border border-border-subtle bg-surface p-3.5">
                <div className="flex items-center gap-1.5 text-xs text-ink-secondary">
                  <TrendingUp className="h-3.5 w-3.5 text-teal" />
                  <span>Capacity Fit</span>
                </div>
                <p className="mt-1 text-lg font-bold text-navy tabular-nums">86%</p>
                <p className="text-[11px] text-ink-muted">Demo corridor</p>
              </div>
              <div className="rounded-xl border border-border-subtle bg-surface p-3.5">
                <p className="text-xs text-ink-secondary">Est. Savings</p>
                <p className="mt-1 text-lg font-bold text-success tabular-nums">~30%</p>
                <p className="text-[11px] text-ink-muted">vs. solo charter</p>
              </div>
              <div className="rounded-xl border border-border-subtle bg-surface p-3.5">
                <p className="text-xs text-ink-secondary">Active Hubs</p>
                <p className="mt-1 text-lg font-bold text-blue tabular-nums">5 Towns</p>
                <p className="text-[11px] text-ink-muted">AP pilot cluster</p>
              </div>
            </div>
          </div>

          {/* Right column: Fleetly-inspired stacked preview + Precision Tools card */}
          <div className="space-y-4 lg:col-span-5">
            <Card>
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-sm">
                    Active Pooled Delivery (Demo)
                  </CardTitle>
                  <Badge variant="teal">86% Deck Fit</Badge>
                </div>
                <p className="text-xs text-ink-secondary">
                  Tenali → Guntur → Vijayawada Autonagar
                </p>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="space-y-2 rounded-lg border border-border-subtle bg-canvas p-3.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-navy">
                      Sri Lakshmi Chilli Traders
                    </span>
                    <span className="font-medium text-ink-primary tabular-nums">
                      420 kg · ₹1,180 est.
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-blue">
                      GreenHarvest Agro Foods
                    </span>
                    <span className="font-medium text-ink-primary tabular-nums">
                      550 kg · ₹1,400 est.
                    </span>
                  </div>
                  <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-border-subtle">
                    <div className="flex h-full w-[86%]">
                      <div className="h-full w-[43%] bg-navy" />
                      <div className="h-full w-[57%] bg-teal" />
                    </div>
                  </div>
                </div>
                <div className="flex items-center justify-between text-xs text-ink-secondary">
                  <span className="flex items-center gap-1.5 text-success">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    1.5T Pickup · 3 ordered stops
                  </span>
                  <span className="tabular-nums">58.4 km (Demo)</span>
                </div>
              </CardContent>
            </Card>

            <Card className="bg-navy text-white">
              <CardContent className="flex items-center justify-between gap-4 p-5">
                <div className="space-y-1">
                  <p className="text-sm font-semibold">
                    Precision Tools for Regional Fleets
                  </p>
                  <p className="text-xs text-white/75">
                    Inspect cargo deck allocation, route stops, and pooled payouts.
                  </p>
                </div>
                <Button
                  variant="accent"
                  size="sm"
                  onClick={() => handleQuickPortal('transporter')}
                  className="shrink-0"
                >
                  Explore
                </Button>
              </CardContent>
            </Card>
          </div>
        </div>

        {/* Tradeshipping (#8) inspired Corridor Quick-Estimate Bar */}
        <Card className="mt-10">
          <CardContent className="grid items-end gap-3 p-4 sm:grid-cols-4 sm:p-5">
            <div className="space-y-1">
              <span className="text-[11px] font-semibold tracking-wide text-ink-secondary uppercase">
                Loading Date
              </span>
              <Input
                type="date"
                value={loadingDate}
                onChange={(e) => setLoadingDate(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <span className="text-[11px] font-semibold tracking-wide text-ink-secondary uppercase">
                Origin Hub
              </span>
              <Select value={origin} onChange={(e) => setOrigin(e.target.value)}>
                <option value="Guntur">Guntur</option>
                <option value="Tenali">Tenali</option>
                <option value="Mangalagiri">Mangalagiri</option>
                <option value="Narasaraopet">Narasaraopet</option>
              </Select>
            </div>
            <div className="space-y-1">
              <span className="text-[11px] font-semibold tracking-wide text-ink-secondary uppercase">
                Destination Hub
              </span>
              <Select
                value={destination}
                onChange={(e) => setDestination(e.target.value)}
              >
                <option value="Vijayawada">Vijayawada</option>
                <option value="Guntur">Guntur</option>
                <option value="Amaravati">Amaravati</option>
                <option value="Narasaraopet">Narasaraopet</option>
              </Select>
            </div>
            <Button onClick={() => handleQuickPortal('business')} className="h-9">
              Find Corridor Pools
              <ArrowRight className="h-4 w-4" />
            </Button>
          </CardContent>
        </Card>
      </section>

      <section className="border-y border-border-subtle bg-surface py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <div className="mb-8 max-w-2xl">
            <h2 className="text-xl font-semibold text-ink-primary">
              Built for Collaborative Rural Freight
            </h2>
            <p className="mt-1 text-sm text-ink-secondary">
              Every trip is structured around shared capacity, route efficiency,
              and fair cost allocation.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {BENEFITS.map((item) => {
              const Icon = item.icon;
              return (
                <Card key={item.title}>
                  <CardHeader>
                    <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-blue-subtle text-blue">
                      <Icon className="h-4 w-4" />
                    </div>
                    <CardTitle>{item.title}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-xs leading-relaxed text-ink-secondary">
                      {item.description}
                    </p>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="mb-8 flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
          <div>
            <h2 className="text-xl font-semibold text-ink-primary">
              Dedicated Portals for Every Participant
            </h2>
            <p className="mt-1 text-sm text-ink-secondary">
              Each role operates in a purpose-built workspace.
            </p>
          </div>
          <Button variant="outline" size="sm" asChild>
            <Link to="/features">Explore All Features</Link>
          </Button>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {SEGMENTS.map((seg) => {
            const Icon = seg.icon;
            return (
              <Card key={seg.role} className="flex flex-col justify-between">
                <CardHeader>
                  <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-navy-subtle text-navy">
                    <Icon className="h-4 w-4" />
                  </div>
                  <CardTitle>{seg.title}</CardTitle>
                </CardHeader>
                <CardContent className="flex flex-1 flex-col justify-between gap-4">
                  <p className="text-xs leading-relaxed text-ink-secondary">
                    {seg.description}
                  </p>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => handleQuickPortal(seg.role)}
                    className="w-full justify-between"
                  >
                    Preview Portal
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Button>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </section>
    </div>
  );
}
