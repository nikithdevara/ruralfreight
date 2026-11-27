import { Bell, Check } from 'lucide-react';
import { Link } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { PageHeader } from '@/components/common/PageHeader';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { useMarkNotificationRead, useRoleNotifications } from '@/hooks/useOperations';
import type { UserRole } from '@/types';

export function NotificationsCenterPage({ role }: { role?: UserRole }) {
  const { data } = useRoleNotifications(role);
  const markRead = useMarkNotificationRead();
  const items = data?.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notifications"
        description="Operational alerts, pooling proposals, and route updates (sample feed)."
      />

      {items.length === 0 ? (
        <EmptyState
          icon={Bell}
          title="No notifications"
          description="All corridor alerts have been reviewed."
        />
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <Card key={item.id}>
              <CardContent className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-ink-primary">
                      {item.title}
                    </span>
                    <Badge variant={item.isRead ? 'neutral' : 'teal'}>
                      {item.isRead ? 'Read' : 'Unread'}
                    </Badge>
                  </div>
                  <p className="text-xs text-ink-secondary">{item.message}</p>
                </div>
                <div className="flex items-center gap-2">
                  {item.actionPath && (
                    <Button variant="outline" size="sm" asChild>
                      <Link to={item.actionPath}>Open</Link>
                    </Button>
                  )}
                  {!item.isRead && (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => markRead.mutate(item.id)}
                    >
                      <Check className="h-4 w-4" />
                      Mark Read
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
