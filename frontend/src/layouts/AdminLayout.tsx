import { Outlet } from 'react-router-dom';
import { AppShell } from '@/components/layout/AppShell';
import { ROLE_NAVIGATION } from '@/data/navigation';

export function AdminLayout() {
  return (
    <AppShell portalMeta={ROLE_NAVIGATION.admin}>
      <Outlet />
    </AppShell>
  );
}
