import { Spinner } from '@components/ui/Spinner';

export function PageLoader() {
  return (
    <div className="flex min-h-[320px] items-center justify-center" role="status">
      <Spinner label="Loading page" />
    </div>
  );
}
