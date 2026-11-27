import { History, LayoutDashboard, Navigation, Truck, User } from 'lucide-react';
import { NavLink, Outlet } from 'react-router-dom';
import { AppShell } from '@/components/layout/AppShell';
import { ROLE_NAVIGATION } from '@/data/navigation';
import { cn } from '@/lib/utils';

const DRIVER_MOBILE_TABS = [
  { label: 'Home', to: '/driver/dashboard', icon: LayoutDashboard },
  { label: 'Trips', to: '/driver/trips', icon: Truck },
  { label: 'Nav', to: '/driver/navigation/trip-01', icon: Navigation },
  { label: 'History', to: '/driver/history', icon: History },
  { label: 'Profile', to: '/driver/profile', icon: User },
];

export function DriverLayout() {
  return (
    <div className="pb-16 lg:pb-0">
      <AppShell portalMeta={ROLE_NAVIGATION.driver}>
        <Outlet />
      </AppShell>

      <nav
        aria-label="Driver mobile navigation"
        className="fixed inset-x-0 bottom-0 z-40 grid grid-cols-5 border-t border-border-subtle bg-surface lg:hidden"
      >
        {DRIVER_MOBILE_TABS.map((tab) => {
          const Icon = tab.icon;
          return (
            <NavLink
              key={tab.to}
              to={tab.to}
              end={tab.to === '/driver/dashboard'}
              className={({ isActive }) =>
                cn(
                  'flex flex-col items-center justify-center gap-0.5 py-2 text-[11px] font-medium',
                  isActive ? 'text-blue' : 'text-ink-secondary',
                )
              }
            >
              <Icon className="h-4 w-4" />
              <span>{tab.label}</span>
            </NavLink>
          );
        })}
      </nav>
    </div>
  );
}
