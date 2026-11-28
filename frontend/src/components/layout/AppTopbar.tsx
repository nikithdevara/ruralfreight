import { LogOut, Menu } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { Avatar } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { ROLE_LABELS } from '@/data/mockUsers';
import { isFastApiMode } from '@/services/apiClient';
import { useAuthStore } from '@/stores/useAuthStore';
import { DevRoleSwitcher } from './DevRoleSwitcher';
import { NotificationPopover } from './NotificationPopover';

export function AppTopbar({
  portalName,
  onOpenMobileMenu,
}: {
  portalName: string;
  onOpenMobileMenu: () => void;
}) {
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const signOut = useAuthStore((s) => s.signOut);

  const handleSignOut = async () => {
    await signOut();
    navigate('/login');
  };

  return (
    <header className="sticky top-0 z-30 flex h-15 items-center justify-between border-b border-border-subtle bg-surface px-4 lg:px-6">
      <div className="flex items-center gap-3">
        <Button
          variant="ghost"
          size="icon"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="lg:hidden"
        >
          <Menu className="h-5 w-5 text-ink-primary" />
        </Button>
        <div className="flex items-center gap-2.5">
          <span className="text-sm font-semibold text-ink-primary">
            {portalName}
          </span>
          {isFastApiMode() ? (
            <Badge variant="teal" className="hidden sm:inline-flex">
              FastAPI Live
            </Badge>
          ) : (
            import.meta.env.DEV && (
              <Badge variant="neutral" className="hidden sm:inline-flex">
                Mock Prototype
              </Badge>
            )
          )}
        </div>
      </div>

      <div className="flex items-center gap-2 sm:gap-3">
        <DevRoleSwitcher />
        <NotificationPopover />

        {user && (
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <button
                type="button"
                className="flex items-center gap-2 rounded-lg border border-border-subtle bg-surface px-2 py-1 text-left hover:bg-canvas focus:outline-none"
              >
                <Avatar initials={user.avatarInitials} className="h-7 w-7 text-[11px]" />
                <div className="hidden md:block">
                  <p className="text-xs font-semibold leading-tight text-ink-primary">
                    {user.fullName}
                  </p>
                  <p className="text-[11px] leading-tight text-ink-secondary">
                    {ROLE_LABELS[user.role]}
                  </p>
                </div>
              </button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56">
              <DropdownMenuLabel>
                <div className="font-semibold text-ink-primary">{user.fullName}</div>
                <div className="text-[11px] font-normal text-ink-secondary">
                  {user.organizationName}
                </div>
              </DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuItem onClick={() => navigate('/')}>
                Public Home
              </DropdownMenuItem>
              <DropdownMenuItem onClick={() => void handleSignOut()} className="text-error">
                <LogOut className="h-3.5 w-3.5" />
                {isFastApiMode() ? 'Sign Out' : 'Sign Out (Mock)'}
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        )}
      </div>
    </header>
  );
}
