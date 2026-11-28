import { ShieldAlert } from 'lucide-react';
import { Link, Navigate, Outlet, useNavigate } from 'react-router-dom';
import { PageLoader } from '@/components/common/PageLoader';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { ROLE_HOME_PATHS, ROLE_LABELS } from '@/data/mockUsers';
import { isFastApiMode } from '@/services/apiClient';
import { useAuthStore } from '@/stores/useAuthStore';
import type { UserRole } from '@/types';

export function RoleGuard({ allowedRole }: { allowedRole: UserRole }) {
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const isInitialized = useAuthStore((s) => s.isInitialized);
  const switchMockRole = useAuthStore((s) => s.switchMockRole);

  if (!isInitialized) {
    return <PageLoader />;
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }

  if (user.role !== allowedRole) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-canvas p-4">
        <Card className="w-full max-w-md">
          <CardHeader>
            <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-warning-subtle text-warning">
              <ShieldAlert className="h-5 w-5" />
            </div>
            <CardTitle className="text-base">Role Access Mismatch</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4 text-sm text-ink-secondary">
            <p>
              You are currently signed in as{' '}
              <strong className="text-ink-primary">{ROLE_LABELS[user.role]}</strong>,
              which cannot access the{' '}
              <strong className="text-ink-primary">{ROLE_LABELS[allowedRole]}</strong>{' '}
              portal.
            </p>
            <div className="flex flex-wrap gap-2">
              <Button variant="outline" size="sm" asChild>
                <Link to={ROLE_HOME_PATHS[user.role]}>
                  Go to {ROLE_LABELS[user.role]} Dashboard
                </Link>
              </Button>
              {import.meta.env.DEV && !isFastApiMode() && (
                <Button
                  size="sm"
                  onClick={() => {
                    switchMockRole(allowedRole);
                    navigate(ROLE_HOME_PATHS[allowedRole]);
                  }}
                >
                  Switch to {ROLE_LABELS[allowedRole]} (Mock)
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return <Outlet />;
}
