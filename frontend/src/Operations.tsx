import { useEffect, useState } from "react";
import { api, date } from "./api";
import {
  PageHeader,
  SectionCard,
  StatCard,
  DataTable,
  StatusPill,
  EmptyState,
  LoadingSkeleton,
  ErrorState,
} from "./components/workspace";

type Snapshot = {
  sampled_at: number;
  scope: string;
  investigations: Record<string, number>;
  archives: Record<string, number>;
  oldest_queued_seconds: number | null;
  expired_running_leases: number;
  oldest_pending_archive_seconds: number | null;
  provider_or_protocol_stops_24h: number;
  unknown_model_stops_24h: number;
  mean_completed_duration_seconds_24h: number | null;
  limits: { max_pending: number; new_per_minute: number };
  heartbeats: {
    id: string;
    component: string;
    state: string;
    age_seconds: number;
    last_seen: number;
  }[];
  heartbeats_truncated: boolean;
};
const age = (value: number | null) =>
  value === null ? "—" : `${Math.round(value)} s`;

export function Operations() {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    const controller = new AbortController();
    async function refresh() {
      try {
        const value = await api<Snapshot>("/api/diagnostics/operations", {
          signal: controller.signal,
          cache: "no-store",
        });
        if (active) {
          setSnapshot(value);
          setError("");
        }
      } catch {
        if (active) {
          setSnapshot(null);
          setError(
            "Operations data is unavailable. Previous measurements have been cleared.",
          );
        }
      } finally {
        if (active) timer = setTimeout(refresh, 5000);
      }
    }
    void refresh();
    return () => {
      active = false;
      controller.abort();
      clearTimeout(timer);
    };
  }, []);
  return (
    <div className="ds-page operations-page">
      <PageHeader
        title="Operations"
        subtitle="Queue depth, archive delivery and recent process heartbeats."
      />
      {error && <ErrorState message={error} />}
      {!snapshot && !error && <LoadingSkeleton label="Loading operations" />}
      {snapshot && (
        <>
          <SectionCard
            title="Investigation activity"
            subtitle={`Sampled ${date(snapshot.sampled_at)}; refreshes every five seconds.`}
          >
            <div className="operations-grid">
              {Object.entries(snapshot.investigations).map(([name, count]) => (
                <StatCard
                  key={name}
                  label={name.replace(/^./, (c) => c.toUpperCase())}
                  value={count}
                />
              ))}
            </div>
            <p className="small muted">
              Pending limit: {snapshot.limits.max_pending} queued/running
              investigations. New submissions: {snapshot.limits.new_per_minute}{" "}
              per rolling minute. Matching retries reuse prior admissions.
            </p>
            <dl className="operations-facts">
              <dt>Oldest queued job</dt>
              <dd>{age(snapshot.oldest_queued_seconds)}</dd>
              <dt>Expired running leases</dt>
              <dd>{snapshot.expired_running_leases}</dd>
              <dt>Mean completed duration · last 24 hours</dt>
              <dd>{age(snapshot.mean_completed_duration_seconds_24h)}</dd>
              <dt>Provider/protocol stops · last 24 hours</dt>
              <dd>{snapshot.provider_or_protocol_stops_24h}</dd>
              <dt>Interrupted unknown model outcomes · last 24 hours</dt>
              <dd>{snapshot.unknown_model_stops_24h}</dd>
            </dl>
            <p className="small muted">
              Durations include queue time. Report-stop counts are persisted
              observations, not account billing or every attempted provider
              request. Expired leases indicate recoverable work, not proof a
              process is dead. This page does not probe the provider, storage or
              Redis.
            </p>
          </SectionCard>
          <SectionCard title="Archive delivery">
            <div className="operations-grid">
              {Object.entries(snapshot.archives).map(([name, count]) => (
                <StatCard
                  key={name}
                  label={name
                    .replaceAll("_", " ")
                    .replace(/^./, (c) => c.toUpperCase())}
                  value={count}
                />
              ))}
            </div>
            <p className="small muted">
              Oldest pending archive:{" "}
              {age(snapshot.oldest_pending_archive_seconds)}. Metadata covers
              retained backends; it does not check object-storage availability.
            </p>
          </SectionCard>
          <SectionCard
            title="Process observations"
            subtitle="Recorded heartbeats from the last 24 hours; newest 50."
          >
            <p className="small muted">
              Recent means observed within 20 seconds; it does not establish
              readiness. Preview-only worker threads are not included.
            </p>
            {!snapshot.heartbeats.length ? (
              <EmptyState
                message="No process heartbeats observed in this window."
                action={
                  <a className="ds-secondary-link" href="#applications">
                    Review applications
                  </a>
                }
              />
            ) : (
              <DataTable>
                <thead>
                  <tr>
                    <th>Process</th>
                    <th>Instance</th>
                    <th>Status</th>
                    <th>Last observed</th>
                  </tr>
                </thead>
                <tbody>
                  {snapshot.heartbeats.map((row) => (
                    <tr key={row.id}>
                      <td>{row.component}</td>
                      <td className="mono">{row.id.slice(0, 8)}</td>
                      <td>
                        <StatusPill status={row.state} />
                      </td>
                      <td>{age(row.age_seconds)} ago</td>
                    </tr>
                  ))}
                </tbody>
              </DataTable>
            )}
            {snapshot.heartbeats_truncated && (
              <p className="small muted">
                Additional older observations are not displayed.
              </p>
            )}
          </SectionCard>
        </>
      )}
    </div>
  );
}
