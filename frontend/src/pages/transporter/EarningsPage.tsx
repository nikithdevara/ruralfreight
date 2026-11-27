import { Info, Wallet } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { PageHeader } from '@/components/common/PageHeader';
import { StatCard } from '@/components/common/StatCard';
import { Alert } from '@/components/ui/alert';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useEarningsSummary } from '@/hooks/useOperations';
import { formatInr } from '@/lib/utils';

export function EarningsPage() {
  const { data } = useEarningsSummary();
  const series = data?.data ?? [];
  const total = series.reduce((acc, p) => acc + p.payoutInr, 0);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Earnings & Settlements"
        description="Monthly fleet payouts and completed pooled trip volume (demo data)."
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Demo Financials: Payout figures are illustrative sample data until
          payment settlement APIs are integrated.
        </span>
      </Alert>

      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          label="5-Month Cumulative (Demo)"
          value={formatInr(total)}
          tone="success"
          icon={Wallet}
        />
        <StatCard
          label="November Payout (Demo)"
          value={formatInr(48500)}
          helperText="23 completed pooled trips"
          tone="primary"
        />
        <StatCard
          label="Pending Settlement"
          value={formatInr(2580)}
          helperText="POOL-AP-108 in progress"
          tone="warning"
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Monthly Payout Trend (Demo)</CardTitle>
        </CardHeader>
        <CardContent className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={series}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
              <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#64748B' }} />
              <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
              <Tooltip />
              <Bar dataKey="payoutInr" name="Payout (₹)" fill="#13A89E" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
}
