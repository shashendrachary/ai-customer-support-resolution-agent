import { Card } from '@components/ui/Card';
import { PageHeader } from '@components/ui/PageHeader';

export default function HomePage() {
  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Frontend foundation"
        title="Support Resolution Platform"
        description="Reusable frontend architecture is initialized without authentication, chat, dashboard workflows, or backend-connected product behavior."
      />

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <h2 className="font-semibold text-foreground">Routing</h2>
          <p className="mt-2 text-sm leading-6 text-muted">
            React Router is configured with lazy-loaded page boundaries.
          </p>
        </Card>
        <Card>
          <h2 className="font-semibold text-foreground">Providers</h2>
          <p className="mt-2 text-sm leading-6 text-muted">
            Theme and query providers are composed at the application root.
          </p>
        </Card>
        <Card>
          <h2 className="font-semibold text-foreground">Components</h2>
          <p className="mt-2 text-sm leading-6 text-muted">
            Common layout and UI primitives are ready for future features.
          </p>
        </Card>
      </div>
    </div>
  );
}
