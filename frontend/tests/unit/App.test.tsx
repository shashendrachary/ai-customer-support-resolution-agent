import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import HomePage from '@pages/Home/HomePage';

import { renderWithProviders } from '../utils';

describe('HomePage', () => {
  it('renders the frontend foundation content', () => {
    renderWithProviders(<HomePage />);

    expect(
      screen.getByRole('heading', { name: 'Support Resolution Platform' }),
    ).toBeInTheDocument();
    expect(screen.getByText('Frontend foundation')).toBeInTheDocument();
  });
});
