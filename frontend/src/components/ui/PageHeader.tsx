type PageHeaderProps = {
  eyebrow?: string;
  title: string;
  description?: string;
};

export function PageHeader({ eyebrow, title, description }: PageHeaderProps) {
  return (
    <div className="max-w-3xl">
      {eyebrow && (
        <p className="text-sm font-medium uppercase tracking-wide text-accent">{eyebrow}</p>
      )}
      <h1 className="mt-3 text-3xl font-semibold tracking-tight text-foreground">{title}</h1>
      {description && <p className="mt-4 text-base leading-7 text-muted">{description}</p>}
    </div>
  );
}
