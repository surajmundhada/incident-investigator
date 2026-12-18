import { createPortal } from "react-dom";
import {
  Activity,
  ArrowRight,
  Check,
  ChevronRight,
  FileSearch,
  FileText,
  Layers,
  Search,
} from "lucide-react";
import { date } from "./api";
import { relativeTimestamp } from "./overviewFormat";
import {
  PageHeader,
  StatCard,
  DataTable,
  StatusPill,
  EmptyState,
  SectionCard,
  LoadingSkeleton,
  ServiceChip,
} from "./components/workspace";
import { Badge } from "./components/ui/badge";
import { Button } from "./components/ui/button";
import { Card } from "./components/ui/card";
import { Input } from "./components/ui/input";
import type { Item } from "./types";

type Props = {
  failed?: boolean;
  all?: boolean;
  currentPage?: number;
  maxPage?: number;
  setPage?: (page: number) => void;
  items: Item[];
  rows: Item[];
  online: boolean;
  loaded: boolean;
  active: number;
  completed: number;
  filter: string;
  status: string;
  visibleCount: number;
  searchHost: HTMLDivElement | null;
  setFilter: (value: string) => void;
  setStatus: (value: string) => void;
  create: () => void;
  select: (id: string) => void;
  viewAll: () => void;
};
export function OverviewDashboard({
  failed = false,
  all = false,
  currentPage = 0,
  maxPage = 0,
  setPage,
  items,
  rows,
  online,
  loaded,
  active,
  completed,
  filter,
  status,
  visibleCount,
  searchHost,
  setFilter,
  setStatus,
  create,
  select,
  viewAll,
}: Props) {
  const metrics = [
    {
      label: "Total cases",
      value: items.length,
      note: "Last 100 saved",
      icon: Layers,
    },
    {
      label: "In progress",
      value: active,
      note: "Running or queued",
      icon: Activity,
    },
    {
      label: "Completed",
      value: completed,
      note: "Ready for review",
      icon: Check,
    },
  ];
  return (
    <section className="stripe-dashboard overview">
      {searchHost &&
        createPortal(
          <label className="stripe-search">
            <Search size={16} />
            <Input
              className="ov:pl-8"
              aria-label="Search investigations"
              placeholder="Search investigations…"
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
            />
          </label>,
          searchHost,
        )}
      <PageHeader
        title={all ? "Investigations" : "Overview"}
        subtitle={
          all
            ? "Search saved cases by service, status or symptom."
            : "Track open cases and jump back into any investigation."
        }
      />
      {!loaded && !failed && <LoadingSkeleton label="Loading investigations" />}
      {!all && (
        <>
          <div className="stripe-metrics overview-stats">
            {metrics.map(({ label, value, note, icon: MetricIcon }) => (
              <article key={label}>
                <StatCard
                  label={label}
                  value={loaded ? value : "—"}
                  note={note}
                  icon={<MetricIcon size={16} />}
                />
              </article>
            ))}
          </div>
          {items.length < 5 && (
            <Card className="stripe-start-card">
              <div className="stripe-start-icon">
                <FileSearch size={16} />
              </div>
              <div>
                <h2>Start with a symptom</h2>
                <p title="Describe what's failing, like 'checkout latency spiking'. We'll collect relevant logs and runbooks into an evidence report.">
                  Describe what's failing, like 'checkout latency spiking'.
                  We'll collect relevant logs and runbooks into an evidence
                  report.
                </p>
              </div>
              <Button variant="outline" size="sm" onClick={create}>
                Describe an issue
                <ArrowRight size={16} />
              </Button>
            </Card>
          )}
        </>
      )}
      <SectionCard className="stripe-cases cases-panel ds-flush">
        <div className="stripe-cases-heading">
          <div>
            <h2 id="cases-title">
              {all ? "Saved cases" : "Recent investigations"}{" "}
              <Badge>{loaded ? items.length : "—"}</Badge>
            </h2>
            <p>
              {all
                ? "Cases from the latest 100 loaded records."
                : "Your recent cases and where they stand"}
            </p>
          </div>
          {!all && (
            <Button variant="link" size="sm" onClick={viewAll}>
              View all
              <ArrowRight size={16} />
            </Button>
          )}
        </div>
        <div className="stripe-table-toolbar">
          <div
            className="stripe-filter-tabs"
            aria-label="Filter investigation status"
          >
            {[
              ["all", "All cases"],
              ["active", "In progress"],
              ["complete", "Completed"],
            ].map(([value, label]) => (
              <button
                key={value}
                aria-pressed={status === value}
                onClick={() => setStatus(value)}
              >
                {label}
              </button>
            ))}
          </div>
          <span>
            {loaded
              ? `${visibleCount} matching ${visibleCount === 1 ? "case" : "cases"}`
              : "Loading cases"}
          </span>
        </div>
        <div className="ds-table-container">
          <DataTable className="stripe-table">
            <thead>
              <tr>
                <th>Investigation</th>
                <th>Service</th>
                <th>Status</th>
                <th className="stripe-numeric">Created</th>
                <th>
                  <span className="sr-only">Open</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((item) => (
                <tr key={item.investigation_id}>
                  <td>
                    <button
                      className="case-title stripe-case-title"
                      title={`${item.title} · CASE ${item.investigation_id.toUpperCase()}`}
                      onClick={() => select(item.investigation_id)}
                    >
                      <span className="stripe-document-icon">
                        <FileText size={16} />
                      </span>
                      <span>
                        <strong>{item.title}</strong>
                        <small>
                          CASE ·{" "}
                          {item.investigation_id.slice(0, 8).toUpperCase()}
                        </small>
                      </span>
                    </button>
                  </td>
                  <td>
                    <ServiceChip>{item.service}</ServiceChip>
                  </td>
                  <td>
                    <StatusPill status={item.status} />
                  </td>
                  <td className="stripe-numeric stripe-date">
                    <span title={date(item.created_at)}>
                      {relativeTimestamp(item.created_at)}
                    </span>
                  </td>
                  <td>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="ov:size-8"
                      aria-label={`Open ${item.title}`}
                      onClick={() => select(item.investigation_id)}
                    >
                      <ChevronRight size={16} />
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </DataTable>
        </div>
        {loaded && !rows.length && (
          <EmptyState
            message={
              !loaded
                ? online
                  ? "Loading investigations…"
                  : "Waiting for the local API"
                : filter || status !== "all"
                  ? "No matching investigations"
                  : "No investigations yet."
            }
            action={
              <Button variant="outline" onClick={create}>
                Describe an issue
              </Button>
            }
          />
        )}
        <footer className="stripe-table-footer">
          <span>
            {rows.length
              ? `${currentPage * (all ? 10 : 6) + 1}–${currentPage * (all ? 10 : 6) + rows.length} of ${visibleCount} matching cases`
              : "0 cases"}
            {!online && loaded && " · saved view; API unavailable"}
          </span>
          {all ? (
            <div className="ds-pagination">
              <Button
                variant="outline"
                size="sm"
                disabled={currentPage === 0}
                onClick={() => setPage?.(currentPage - 1)}
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={currentPage >= maxPage}
                onClick={() => setPage?.(currentPage + 1)}
              >
                Next
              </Button>
            </div>
          ) : (
            <span>Latest 100 loaded</span>
          )}
        </footer>
      </SectionCard>
    </section>
  );
}
