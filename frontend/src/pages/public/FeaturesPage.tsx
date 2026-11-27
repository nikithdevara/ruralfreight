import { Layers, Navigation, ReceiptIndianRupee, Route, Truck } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

const FEATURE_BLOCKS = [
  {
    title: 'Shipment Pooling Engine',
    description:
      'Evaluates route overlap, pickup windows, and cargo compatibility (stackability, covered-body requirements) to group partial loads.',
    icon: Layers,
  },
  {
    title: 'Vehicle Capacity Optimization',
    description:
      'Visualizes multi-business cargo allocation inside Tata Ace, Bolero Pickup, and Eicher LCV decks by weight and cubic volume.',
    icon: Truck,
  },
  {
    title: 'Multi-Stop Route Optimization',
    description:
      'Interactive map-based route planning with ordered pickup and delivery stops, editable service times, and stop sequencing.',
    icon: Route,
  },
  {
    title: 'Transparent Cost Allocation',
    description:
      'Breaks down shared vehicle costs across participating businesses with clear solo-vs-pooled savings assumptions.',
    icon: ReceiptIndianRupee,
  },
  {
    title: 'Driver Delivery Coordination',
    description:
      'Mobile-first trip execution with ordered stop checklists, arrival timestamps, and proof-of-delivery capture.',
    icon: Navigation,
  },
];

export function FeaturesPage() {
  return (
    <div className="mx-auto max-w-6xl space-y-10 px-4 py-12 sm:px-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div className="space-y-2">
          <h1 className="text-3xl font-bold tracking-tight text-navy">
            Solutions &amp; Platform Features
          </h1>
          <p className="max-w-2xl text-base text-ink-secondary">
            Purpose-built capabilities for collaborative freight optimization in
            regional Indian corridors.
          </p>
        </div>
        <Button asChild>
          <Link to="/register">Get Started</Link>
        </Button>
      </div>

      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {FEATURE_BLOCKS.map((feature) => {
          const Icon = feature.icon;
          return (
            <Card key={feature.title}>
              <CardHeader>
                <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-teal-subtle text-teal">
                  <Icon className="h-4 w-4" />
                </div>
                <CardTitle className="text-base">{feature.title}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm leading-relaxed text-ink-secondary">
                  {feature.description}
                </p>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
