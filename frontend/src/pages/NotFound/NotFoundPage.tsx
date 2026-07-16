import { Link } from 'react-router-dom';

import { Card } from '@components/ui/Card';

export default function NotFoundPage() {
  return (
    <Card className="mx-auto max-w-xl text-center">
      <p className="text-sm font-medium uppercase tracking-wide text-accent">404</p>
      <h1 className="mt-3 text-2xl font-semibold text-foreground">Page not found</h1>
      <p className="mt-3 text-sm leading-6 text-muted">
        The requested frontend route does not exist in the application foundation.
      </p>
      <Link
        className="mt-6 inline-flex h-10 items-center justify-center rounded-md bg-accent px-4 text-sm font-medium text-accent-foreground transition hover:bg-accent/90 focus:outline-none focus:ring-2 focus:ring-ring"
        to="/"
      >
        Return home
      </Link>
    </Card>
  );
}
