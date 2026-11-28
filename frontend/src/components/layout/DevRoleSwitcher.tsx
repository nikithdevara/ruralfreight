import { ChevronsUpDown, ShieldAlert } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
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
import { ROLE_HOME_PATHS, ROLE_LABELS } from '@/data/mockUsers';
import { isFastApiMode } from '@/services/apiClient';
import { useAuthStore } from '@/stores/useAuthStore';
import type { UserRole } from '@/types';

const ROLES: UserRole[] = ['business', 'transporter', 'driver', 'admin'];

export function DevRoleSwitcher() {
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const switchMockRole = useAuthStore((s) => s.switchMockRole);

  if (!import.meta.env.DEV || isFastApiMode()) {
    return null;
  }

  const handleSelectRole = (role: UserRole) => {
    switchMockRole(role);
    navigate(ROLE_HOME_PATHS[role]);
  };

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="outline"
          size="sm"
          className="h-8 gap-2 border-warning/40 bg-warning-subtle/60 text-xs font-medium text-ink-primary hover:bg-warning-subtle"
        >
          <ShieldAlert className="h-3.5 w-3.5 text-warning" />
          <span className="hidden sm:inline">Mock Role:</span>
          <span className="font-semibold">
            {user ? ROLE_LABELS[user.role] : 'Guest'}
          </span>
          <ChevronsUpDown className="h-3 w-3 text-ink-secondary" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-60">
        <DropdownMenuLabel className="flex items-center justify-between">
          <span>Dev Mock Role Switcher</span>
          <Badge variant="warning">DEV</Badge>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        {ROLES.map((role) => {
          const isCurrent = user?.role === role;
          return (
            <DropdownMenuItem
              key={role}
              onClick={() => handleSelectRole(role)}
              className="justify-between"
            >
              <span>{ROLE_LABELS[role]}</span>
              {isCurrent && <Badge variant="teal">Active</Badge>}
            </DropdownMenuItem>
          );
        })}
        <DropdownMenuSeparator />
        <DropdownMenuItem onClick={() => navigate('/')}>
          View Public Website
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
