import {
  Component,
  Suspense,
  type ComponentProps,
  type ReactNode,
} from "react";
import { AlertCircle } from "lucide-react";
import { Badge } from "./ui/badge";
import { Card } from "./ui/card";
import { cn } from "../lib/utils";

export function PageHeader({
  title,
  subtitle,
  action,
  titleId,
}: {
  titleId?: string;
  title: string;
  subtitle: string;
  action?: ReactNode;
}) {
  return (
    <header className="ds-page-header">
      <div>
        <h1 id={titleId}>{title}</h1>
        <p title={subtitle}>{subtitle}</p>
      </div>
      {action}
    </header>
  );
}
export function SectionCard({
  title,
  subtitle,
  action,
  className,
  children,
  ...props
}: ComponentProps<"div"> & {
  title?: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <Card className={cn("ds-section-card", className)} {...props}>
      {title && (
        <header className="ds-section-heading">
          <div>
            <h2>{title}</h2>
            {subtitle && <p>{subtitle}</p>}
          </div>
          {action}
        </header>
      )}
      {children}
    </Card>
  );
}
export function StatCard({
  label,
  value,
  note,
  icon,
  className,
}: {
  label: string;
  value: ReactNode;
  note?: string;
  icon?: ReactNode;
  className?: string;
}) {
  return (
    <Card className={cn("stripe-metric ds-stat-card", className)}>
      <div className="stripe-metric-heading">
        <span>{label}</span>
        {icon}
      </div>
      <strong>{value}</strong>
      {note && <span className="stripe-metric-note">{note}</span>}
    </Card>
  );
}
export function StatusPill({
  status,
  className,
}: {
  status: string;
  className?: string;
}) {
  const label = ["queued", "running"].includes(status)
    ? "In progress"
    : status.replaceAll("_", " ").replace(/^./, (value) => value.toUpperCase());
  const variant = ["complete", "available", "recent", "connected"].includes(
    status,
  )
    ? "success"
    : ["queued", "running", "pending_upload"].includes(status)
      ? "warning"
      : ["failed", "unavailable", "stale", "error"].includes(status)
        ? "destructive"
        : "secondary";
  return (
    <Badge
      variant={variant}
      className={cn("ds-status-pill", className)}
      data-status={status}
    >
      {label}
    </Badge>
  );
}
export function ServiceChip({ children }: { children: string }) {
  return (
    <span className="stripe-service" title={children}>
      {children}
    </span>
  );
}
export function DataTable({ className, ...props }: ComponentProps<"table">) {
  return (
    <div className="table-scroll ds-table-scroll">
      <table className={cn("ds-data-table", className)} {...props} />
    </div>
  );
}
export function EmptyState({
  message,
  action,
}: {
  message: string;
  action: ReactNode;
}) {
  return (
    <div className="ds-empty-state">
      <p>{message}</p>
      {action}
    </div>
  );
}
export function LoadingSkeleton({
  label = "Loading page",
}: {
  label?: string;
}) {
  return (
    <div className="ds-loading" role="status" aria-label={label}>
      <span className="sr-only">{label}</span>
      <div className="ds-skeleton ds-skeleton-title" />
      <div className="ds-skeleton ds-skeleton-line" />
      <div className="ds-skeleton ds-skeleton-card" />
      <div className="ds-skeleton ds-skeleton-card" />
    </div>
  );
}
export function ErrorState({ message }: { message: string }) {
  return (
    <div className="ds-error-state" role="alert">
      <AlertCircle size={16} />
      <p>{message}</p>
    </div>
  );
}
class RenderBoundary extends Component<
  { children: ReactNode },
  { failed: boolean }
> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? (
      <SectionCard>
        <ErrorState message="This view could not be displayed." />
        <a href="#">Return to Overview</a>
      </SectionCard>
    ) : (
      this.props.children
    );
  }
}
export function PageBoundary({ children }: { children: ReactNode }) {
  return (
    <RenderBoundary>
      <Suspense fallback={<LoadingSkeleton />}>{children}</Suspense>
    </RenderBoundary>
  );
}
