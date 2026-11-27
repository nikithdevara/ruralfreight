import { Outlet } from 'react-router-dom';
import { AppShell } from '@/components/layout/AppShell';
import { ROLE_NAVIGATION } from '@/data/navigation';

export function BusinessLayout() {
  return (
    <AppShell portalMeta={ROLE_NAVIGATION.business}>
      <Outlet />
    </AppShell>
  );
}
