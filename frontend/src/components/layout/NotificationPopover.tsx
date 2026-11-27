import { Bell } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useNotifications } from '@/hooks/useNotifications';
import { useAuthStore } from '@/stores/useAuthStore';

export function NotificationPopover() {
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const { data } = useNotifications(user?.role);
  const items = data?.data ?? [];

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label="Open notifications"
          className="relative h-8 w-8"
        >
          <Bell className="h-4 w-4 text-ink-secondary" />
          {items.length > 0 && (
            <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-teal" />
          )}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-80">
        <DropdownMenuLabel>Notifications (Sample)</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {items.length === 0 ? (
          <div className="px-3 py-4 text-xs text-ink-secondary">
            No sample notifications for this role.
          </div>
        ) : (
          items.map((item) => (
            <DropdownMenuItem
              key={item.id}
              onClick={() => item.actionPath && navigate(item.actionPath)}
              className="flex-col items-start gap-0.5 py-2.5"
            >
              <span className="text-xs font-semibold text-ink-primary">
                {item.title}
              </span>
              <span className="text-xs text-ink-secondary">{item.message}</span>
            </DropdownMenuItem>
          ))
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
