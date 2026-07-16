import { render, screen } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { describe, expect, it } from 'vitest';

import { AppProviders } from '@app/providers';
import { appRoutes } from '@app/router';

describe('Router', () => {
  it('renders the home route', async () => {
    const router = createMemoryRouter(appRoutes, {
      future: { v7_relativeSplatPath: true },
      initialEntries: ['/'],
    });

    render(
      <AppProviders>
        <RouterProvider router={router} future={{ v7_startTransition: true }} />
      </AppProviders>,
    );

    expect(
      await screen.findByRole('heading', { name: 'Support Resolution Platform' }),
    ).toBeInTheDocument();
  });

  it('renders the not found route', async () => {
    const router = createMemoryRouter(appRoutes, {
      future: { v7_relativeSplatPath: true },
      initialEntries: ['/unknown-route'],
    });

    render(
      <AppProviders>
        <RouterProvider router={router} future={{ v7_startTransition: true }} />
      </AppProviders>,
    );

    expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument();
  });
});
