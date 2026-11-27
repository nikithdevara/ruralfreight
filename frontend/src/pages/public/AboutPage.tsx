import { Target, Compass, CheckCircle2, AlertTriangle } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

const OBJECTIVES = [
  'Reduce per-shipment freight expenses for rural and semi-urban MSMEs through load pooling.',
  'Increase payload utilization for local LCV and pickup operators on return and regional legs.',
  'Provide transparent, auditable solo-vs-pooled cost comparisons before approval.',
  'Coordinate multi-stop pickups and deliveries with clear mobile workflows for drivers.',
];

export function AboutPage() {
  return (
    <div className="mx-auto max-w-5xl space-y-10 px-4 py-12 sm:px-6">
      <div className="space-y-3">
        <h1 className="text-3xl font-bold tracking-tight text-navy">
          About RuralFreight
        </h1>
        <p className="max-w-3xl text-base text-ink-secondary">
          Move Together. Pay Smarter. We are building collaborative freight
          intelligence tailored to semi-urban mandi towns, agro-clusters, and
          regional manufacturing hubs.
        </p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-warning-subtle text-warning">
              <AlertTriangle className="h-4 w-4" />
            </div>
            <CardTitle className="text-base">The Problem</CardTitle>
          </CardHeader>
          <CardContent className="text-sm leading-relaxed text-ink-secondary">
            Small businesses in towns like Guntur, Tenali, Mangalagiri, and
            Narasaraopet often ship 200–600 kg loads but pay full-vehicle rates
            for 1–3 ton trucks, while nearby transporters travel with 40–60%
            empty deck space.
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="mb-2 flex h-9 w-9 items-center justify-center rounded-lg bg-teal-subtle text-teal">
              <Target className="h-4 w-4" />
            </div>
            <CardTitle className="text-base">Our Mission &amp; Vision</CardTitle>
          </CardHeader>
          <CardContent className="text-sm leading-relaxed text-ink-secondary">
            Make regional freight affordable and predictable by grouping
            compatible shipments into optimized multi-stop routes—turning
            fragmented rural transport into a shared, high-utilization network.
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Compass className="h-4 w-4 text-blue" />
            <CardTitle className="text-base">Core Product Objectives</CardTitle>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          {OBJECTIVES.map((obj) => (
            <div key={obj} className="flex items-start gap-2.5 text-sm text-ink-secondary">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" />
              <span>{obj}</span>
            </div>
          ))}
          <div className="pt-4">
            <Button asChild>
              <Link to="/how-it-works">See How Pooling Works</Link>
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
