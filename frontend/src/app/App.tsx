import { RouterProvider, createBrowserRouter } from 'react-router-dom';

import { ErrorBoundary } from '@components/common/ErrorBoundary';

import { AppProviders } from './providers';
import { appRoutes } from './router';

const router = createBrowserRouter(appRoutes, {
  future: {
    v7_relativeSplatPath: true,
  },
});

export function App() {
  return (
    <AppProviders>
      <ErrorBoundary>
        <RouterProvider router={router} future={{ v7_startTransition: true }} />
      </ErrorBoundary>
    </AppProviders>
  );
}
