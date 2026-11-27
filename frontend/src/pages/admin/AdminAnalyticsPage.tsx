import { Info } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { PageHeader } from '@/components/common/PageHeader';
import { Alert } from '@/components/ui/alert';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useEarningsSummary } from '@/hooks/useOperations';
import { useRoleDashboard } from '@/hooks/useRoleDashboard';

export function AdminAnalyticsPage() {
  const { data: dash } = useRoleDashboard('admin');
  const { data: monthly } = useEarningsSummary();

  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics & Reports"
        description="Platform-wide shipment volume, cost efficiency, and fleet utilization trends."
      />

      <Alert variant="info">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-blue" />
        <span className="text-xs">
          Demo Analytics: Trend charts display sample corridor metrics for
          prototype review.
        </span>
      </Alert>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">
              Solo vs. Pooled Corridor Cost (Demo)
            </CardTitle>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dash?.data.costSeries ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
                <XAxis dataKey="corridor" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                <Tooltip />
                <Bar dataKey="soloInr" name="Solo Baseline (₹)" fill="#17324D" radius={[4, 4, 0, 0]} />
                <Bar dataKey="pooledInr" name="Pooled Cost (₹)" fill="#13A89E" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">
              Monthly Pooled Trip Volume (Demo)
            </CardTitle>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={monthly?.data ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#64748B' }} />
                <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="trips"
                  name="Pooled Trips"
                  stroke="#2878C8"
                  strokeWidth={2.5}
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
