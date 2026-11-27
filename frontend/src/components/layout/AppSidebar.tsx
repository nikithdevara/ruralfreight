import {
  Activity,
  BarChart3,
  Bell,
  Building2,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  ExternalLink,
  FileCheck2,
  GitCompare,
  History,
  Layers,
  LayoutDashboard,
  MessageSquareWarning,
  Navigation,
  Package,
  PackagePlus,
  Radar,
  Route,
  Settings,
  Truck,
  User,
  Users,
  Wallet,
  type LucideIcon,
} from 'lucide-react';
import { Link, NavLink } from 'react-router-dom';
import { BrandLogo } from '@/components/common/BrandLogo';
import type { NavItemConfig, RolePortalMeta } from '@/data/navigation';
import { cn } from '@/lib/utils';

const ICON_MAP: Record<NavItemConfig['iconName'], LucideIcon> = {
  LayoutDashboard,
  PackagePlus,
  Package,
  GitCompare,
  Layers,
  CheckCircle2,
  Radar,
  History,
  Bell,
  Building2,
  Truck,
  ClipboardCheck,
  Route,
  Wallet,
  Navigation,
  User,
  Users,
  FileCheck2,
  Activity,
  MessageSquareWarning,
  BarChart3,
  Settings,
};

export function AppSidebar({
  portalMeta,
  collapsed = false,
  onToggleCollapse,
  onNavigate,
}: {
  portalMeta: RolePortalMeta;
  collapsed?: boolean;
  onToggleCollapse?: () => void;
  onNavigate?: () => void;
}) {
  return (
    <div className="flex h-full flex-col bg-navy text-white">
      <div className="flex h-15 shrink-0 items-center justify-between border-b border-white/10 px-4">
        <Link to="/" onClick={onNavigate} className="focus:outline-none">
          <BrandLogo compact={collapsed} tone="light" />
        </Link>
        {onToggleCollapse && (
          <button
            type="button"
            onClick={onToggleCollapse}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            className="hidden rounded-md p-1 text-white/65 hover:bg-white/10 hover:text-white lg:inline-flex"
          >
            {collapsed ? (
              <ChevronRight className="h-4 w-4" />
            ) : (
              <ChevronLeft className="h-4 w-4" />
            )}
          </button>
        )}
      </div>

      {!collapsed && (
        <div className="shrink-0 border-b border-white/10 px-4 py-3">
          <p className="text-xs font-semibold text-white">{portalMeta.portalName}</p>
          <p className="text-[11px] text-white/65">{portalMeta.subtitle}</p>
        </div>
      )}

      <nav
        aria-label={`${portalMeta.portalName} navigation`}
        className="flex-1 space-y-0.5 overflow-y-auto p-3"
      >
        {portalMeta.navItems.map((item) => {
          const Icon = ICON_MAP[item.iconName];
          return (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path.endsWith('/dashboard')}
              onClick={onNavigate}
              className={({ isActive }) =>
                cn(
                  'flex items-center justify-between gap-2.5 rounded-md px-3 py-2 text-xs font-medium transition-colors',
                  isActive
                    ? 'bg-blue text-white'
                    : 'text-white/75 hover:bg-white/10 hover:text-white',
                  collapsed && 'justify-center px-2',
                )
              }
            >
              <span className="flex items-center gap-2.5 truncate">
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </span>
              {!collapsed && item.badge && (
                <span className="rounded bg-white/15 px-1.5 py-0.5 text-[10px] font-medium text-white/90">
                  {item.badge}
                </span>
              )}
            </NavLink>
          );
        })}
      </nav>

      <div className="shrink-0 border-t border-white/10 p-3">
        <Link
          to="/"
          onClick={onNavigate}
          className={cn(
            'flex items-center gap-2 rounded-md px-3 py-2 text-xs font-medium text-white/70 hover:bg-white/10 hover:text-white',
            collapsed && 'justify-center px-2',
          )}
        >
          <ExternalLink className="h-3.5 w-3.5 shrink-0" />
          {!collapsed && <span>Public Website</span>}
        </Link>
      </div>
    </div>
  );
}
