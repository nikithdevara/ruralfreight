import { CheckCircle2, Clock } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { useComplaints, useUpdateComplaintStatus } from '@/hooks/useOperations';

export function AdminComplaintsPage() {
  const { data } = useComplaints();
  const updateStatus = useUpdateComplaintStatus();
  const complaints = data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Complaints & Disputes"
        description="Review reported loading delays, billing inquiries, and route issues."
      />

      <div className="grid gap-4 md:grid-cols-2">
        {complaints.map((c) => (
          <Card key={c.id}>
            <CardContent className="space-y-4 p-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-xs font-semibold text-navy">
                    {c.referenceCode}
                  </span>
                  <p className="text-sm font-semibold text-ink-primary">
                    {c.reportedBy}
                  </p>
                </div>
                <Badge
                  variant={
                    c.status === 'resolved'
                      ? 'success'
                      : c.status === 'in_review'
                        ? 'warning'
                        : 'error'
                  }
                >
                  {c.status.replace('_', ' ')}
                </Badge>
              </div>

              <p className="text-xs leading-relaxed text-ink-secondary">
                {c.summary}
              </p>

              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={c.status === 'in_review'}
                  onClick={() =>
                    updateStatus.mutate({ id: c.id, status: 'in_review' })
                  }
                >
                  <Clock className="h-3.5 w-3.5 text-warning" />
                  Mark In Review
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={c.status === 'resolved'}
                  onClick={() =>
                    updateStatus.mutate({ id: c.id, status: 'resolved' })
                  }
                >
                  <CheckCircle2 className="h-3.5 w-3.5 text-success" />
                  Resolve
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
