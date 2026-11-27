import * as React from 'react';
import { Sheet, SheetContent } from '@/components/ui/sheet';
import type { RolePortalMeta } from '@/data/navigation';
import { cn } from '@/lib/utils';
import { useUiStore } from '@/stores/useUiStore';
import { AppSidebar } from './AppSidebar';
import { AppTopbar } from './AppTopbar';

export function AppShell({
  portalMeta,
  children,
}: {
  portalMeta: RolePortalMeta;
  children: React.ReactNode;
}) {
  const isSidebarCollapsed = useUiStore((s) => s.isSidebarCollapsed);
  const isMobileNavOpen = useUiStore((s) => s.isMobileNavOpen);
  const toggleSidebarCollapsed = useUiStore((s) => s.toggleSidebarCollapsed);
  const setMobileNavOpen = useUiStore((s) => s.setMobileNavOpen);

  return (
    <div className="flex min-h-screen bg-canvas text-ink-primary">
      <aside
        className={cn(
          'hidden shrink-0 border-r border-navy/20 transition-all duration-200 lg:block',
          isSidebarCollapsed ? 'w-17' : 'w-64',
        )}
      >
        <div className="sticky top-0 h-screen">
          <AppSidebar
            portalMeta={portalMeta}
            collapsed={isSidebarCollapsed}
            onToggleCollapse={toggleSidebarCollapsed}
          />
        </div>
      </aside>

      <Sheet open={isMobileNavOpen} onOpenChange={setMobileNavOpen}>
        <SheetContent side="left" title={portalMeta.portalName} className="p-0">
          <AppSidebar
            portalMeta={portalMeta}
            onNavigate={() => setMobileNavOpen(false)}
          />
        </SheetContent>
      </Sheet>

      <div className="flex min-w-0 flex-1 flex-col">
        <AppTopbar
          portalName={portalMeta.portalName}
          onOpenMobileMenu={() => setMobileNavOpen(true)}
        />
        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">
          {children}
        </main>
      </div>
    </div>
  );
}
