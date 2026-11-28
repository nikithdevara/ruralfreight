import { Suspense, useEffect } from 'react';
import { QueryClientProvider } from '@tanstack/react-query';
import { PageLoader } from '@/components/common/PageLoader';
import { queryClient } from '@/lib/queryClient';
import { AppRouter } from '@/routes/AppRouter';
import { isFastApiMode } from '@/services/apiClient';
import { useAuthStore } from '@/stores/useAuthStore';

export function App() {
  const restoreSession = useAuthStore((s) => s.restoreSession);

  useEffect(() => {
    if (isFastApiMode()) {
      void restoreSession();
    }
  }, [restoreSession]);

  return (
    <QueryClientProvider client={queryClient}>
      <Suspense fallback={<PageLoader />}>
        <AppRouter />
      </Suspense>
    </QueryClientProvider>
  );
}

export default App;
