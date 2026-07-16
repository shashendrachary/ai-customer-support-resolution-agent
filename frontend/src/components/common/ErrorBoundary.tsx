import { Component, type ErrorInfo, type ReactNode } from 'react';

import { Button } from '@components/ui/Button';
import { Card } from '@components/ui/Card';

type ErrorBoundaryProps = {
  children: ReactNode;
};

type ErrorBoundaryState = {
  hasError: boolean;
};

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = {
    hasError: false,
  };

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Unhandled frontend error', { error, errorInfo });
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-surface px-6 text-foreground">
          <Card className="max-w-lg text-center">
            <h1 className="text-xl font-semibold">Something went wrong</h1>
            <p className="mt-3 text-sm text-muted">
              The application shell encountered an unexpected rendering error.
            </p>
            <Button className="mt-6" onClick={() => window.location.reload()}>
              Reload application
            </Button>
          </Card>
        </div>
      );
    }

    return this.props.children;
  }
}
