import { CheckCircle2, XCircle } from 'lucide-react';
import { PageHeader } from '@/components/common/PageHeader';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { ROLE_LABELS } from '@/data/mockUsers';
import { useAdminUsers, useUpdateUserVerification } from '@/hooks/useAdminDirectory';

export function AdminVerificationPage() {
  const { data } = useAdminUsers();
  const updateVerification = useUpdateUserVerification();
  const users = data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Participant Verification"
        description="Review business registrations, fleet permits, and driver licenses."
      />

      <div className="grid gap-4 md:grid-cols-2">
        {users.map((u) => (
          <Card key={u.id}>
            <CardContent className="space-y-4 p-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-sm font-semibold text-ink-primary">{u.fullName}</p>
                  <p className="text-xs text-ink-secondary">
                    {ROLE_LABELS[u.role]} · {u.organizationName}
                  </p>
                </div>
                <Badge
                  variant={
                    u.verificationStatus === 'verified'
                      ? 'success'
                      : u.verificationStatus === 'pending'
                        ? 'warning'
                        : 'error'
                  }
                >
                  {u.verificationStatus}
                </Badge>
              </div>

              <div className="rounded-md border border-border-subtle bg-canvas p-3 text-xs">
                <span className="text-ink-secondary">Submitted Document: </span>
                <span className="font-mono font-medium text-ink-primary">
                  {u.documentRef}
                </span>
              </div>

              <div className="flex gap-2">
                <Button
                  size="sm"
                  variant="outline"
                  disabled={u.verificationStatus === 'verified'}
                  onClick={() =>
                    updateVerification.mutate({
                      userId: u.id,
                      verificationStatus: 'verified',
                    })
                  }
                >
                  <CheckCircle2 className="h-3.5 w-3.5 text-success" />
                  Approve
                </Button>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={u.verificationStatus === 'rejected'}
                  onClick={() =>
                    updateVerification.mutate({
                      userId: u.id,
                      verificationStatus: 'rejected',
                    })
                  }
                >
                  <XCircle className="h-3.5 w-3.5 text-error" />
                  Reject
                </Button>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
