import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { formatInr } from '@/lib/utils';
import type { CostAllocation } from '@/types';

export function CostAllocationVisualizer({
  allocations,
  assumptions,
}: {
  allocations: CostAllocation[];
  assumptions: string[];
}) {
  const totalSolo = allocations.reduce((a, b) => a + b.soloBaselineInr, 0);
  const totalPooled = allocations.reduce((a, b) => a + b.allocatedAmountInr, 0);
  const totalSavings = Math.max(0, totalSolo - totalPooled);
  const savingsPct = totalSolo > 0 ? Math.round((totalSavings / totalSolo) * 100) : 0;

  const chartData = allocations.map((a, idx) => ({
    name: `Shipper ${idx + 1}`,
    solo: a.soloBaselineInr,
    pooled: a.allocatedAmountInr,
  }));

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-ink-secondary">Combined Solo Baseline</p>
            <p className="mt-1 text-2xl font-semibold tabular-nums">
              {formatInr(totalSolo)}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-ink-secondary">Total Pooled Cost (Demo)</p>
            <p className="mt-1 text-2xl font-semibold text-blue tabular-nums">
              {formatInr(totalPooled)}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-ink-secondary">Illustrative Savings</p>
            <div className="mt-1 flex items-center gap-2">
              <span className="text-2xl font-semibold text-success tabular-nums">
                {formatInr(totalSavings)}
              </span>
              <Badge variant="success">{savingsPct}% (Demo)</Badge>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="text-base">
              Solo vs. Pooled Allocation Breakdown (Demo)
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {allocations.map((alloc, idx) => {
              const rate =
                alloc.soloBaselineInr > 0
                  ? Math.round((alloc.savingsInr / alloc.soloBaselineInr) * 100)
                  : 0;
              const filledSegments = Math.max(1, Math.round((rate / 100) * 20));
              return (
                <div
                  key={alloc.id}
                  className="space-y-2.5 rounded-lg border border-border-subtle bg-canvas p-4"
                >
                  <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
                    <div>
                      <p className="text-sm font-semibold text-ink-primary">
                        Participating Business #{idx + 1} · {alloc.weightSharePct}% payload share
                      </p>
                      <p className="text-xs text-ink-secondary">
                        Basis: Weight + corridor distance hybrid (illustrative)
                      </p>
                    </div>
                    <div className="flex items-center gap-3 text-xs tabular-nums">
                      <span className="text-ink-secondary line-through">
                        {formatInr(alloc.soloBaselineInr)}
                      </span>
                      <span className="text-sm font-semibold text-navy">
                        {formatInr(alloc.allocatedAmountInr)}
                      </span>
                      <Badge variant="success">{rate}% Saved</Badge>
                    </div>
                  </div>

                  {/* Opsolute (#3) inspired segmented savings meter */}
                  <div className="flex items-center gap-1">
                    {Array.from({ length: 20 }).map((_, segIdx) => (
                      <span
                        key={segIdx}
                        className={`h-2.5 flex-1 rounded-[2px] ${
                          segIdx < filledSegments ? 'bg-teal' : 'bg-border-subtle'
                        }`}
                      />
                    ))}
                  </div>
                </div>
              );
            })}

            <div className="rounded-lg border border-border-subtle bg-surface p-3 text-xs text-ink-secondary">
              <p className="font-semibold text-ink-primary">Cost Model Assumptions</p>
              <ul className="mt-1.5 list-disc space-y-1 pl-4">
                {assumptions.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle className="text-base">Visual Comparison (INR)</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                <Tooltip />
                <Bar dataKey="solo" name="Solo Cost (₹)" fill="#17324D" radius={[4, 4, 0, 0]} />
                <Bar dataKey="pooled" name="Pooled Share (₹)" fill="#13A89E" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
