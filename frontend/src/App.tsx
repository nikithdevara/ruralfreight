import { Suspense } from 'react';
import { QueryClientProvider } from '@tanstack/react-query';
import { PageLoader } from '@/components/common/PageLoader';
import { queryClient } from '@/lib/queryClient';
import { AppRouter } from '@/routes/AppRouter';

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Suspense fallback={<PageLoader />}>
        <AppRouter />
      </Suspense>
    </QueryClientProvider>
  );
}

export default App;
