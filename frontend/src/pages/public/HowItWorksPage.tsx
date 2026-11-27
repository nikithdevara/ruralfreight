import { ArrowRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

const STEPS = [
  {
    step: 1,
    title: 'Business Submits Shipment',
    detail: 'Enter cargo weight, dimensions, pickup window, and destination hub.',
  },
  {
    step: 2,
    title: 'Compatible Shipments Identified',
    detail: 'Corridor, time-window, and cargo-handling compatibility are evaluated.',
  },
  {
    step: 3,
    title: 'Shipments Pooled Together',
    detail: 'Suitable partial loads from multiple local businesses are grouped.',
  },
  {
    step: 4,
    title: 'Vehicle & Route Optimized',
    detail: 'Available transporter capacity is verified and pickup/drop stops are sequenced.',
  },
  {
    step: 5,
    title: 'Shared Cost Allocated',
    detail: 'Each shipper sees its fair allocated cost compared against a solo trip.',
  },
  {
    step: 6,
    title: 'Business Approves & Transporter Accepts',
    detail: 'Both parties review clear terms before vehicle dispatch.',
  },
  {
    step: 7,
    title: 'Driver Delivers Along Route',
    detail: 'Drivers follow ordered stops and capture pickup and delivery confirmations.',
  },
];

export function HowItWorksPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-10 px-4 py-12 sm:px-6">
      <div className="space-y-3">
        <h1 className="text-3xl font-bold tracking-tight text-navy">
          How RuralFreight Works
        </h1>
        <p className="max-w-2xl text-base text-ink-secondary">
          A transparent 7-step collaborative workflow connecting small shippers,
          local fleet owners, and delivery drivers.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {STEPS.map((item) => (
          <Card key={item.step}>
            <CardHeader className="flex flex-row items-center gap-3 pb-2">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-navy text-xs font-semibold text-white">
                {item.step}
              </span>
              <CardTitle className="text-sm">{item.title}</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-xs leading-relaxed text-ink-secondary">
                {item.detail}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="flex flex-wrap gap-3">
        <Button asChild>
          <Link to="/register">
            Create an Account
            <ArrowRight className="h-4 w-4" />
          </Link>
        </Button>
        <Button variant="outline" asChild>
          <Link to="/features">Explore Platform Features</Link>
        </Button>
      </div>
    </div>
  );
}
