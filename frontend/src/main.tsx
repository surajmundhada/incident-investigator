import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { api, date, download } from "./api";
import type {
  Evidence,
  Investigation,
  Passage,
  ProgressEvent,
  Reference,
} from "./types";
import "./style.css";
import { App } from "./App";
import { ArtifactPanel } from "./ArtifactPanel";
import { Icon } from "./Icon";
import { NewIncident } from "./NewIncident";
import { SharingExport } from "./SharingExport";
import {
  PageHeader,
  SectionCard,
  StatusPill,
  EmptyState,
  LoadingSkeleton,
  ErrorState,
  ServiceChip,
  StatCard,
} from "./components/workspace";
import { Button } from "./components/ui/button";

const terminal = new Set(["complete", "failed", "cancelled"]);
const statusLabel = (value: string) => value.replaceAll("_", " ");
function Badge({ value }: { value: string }) {
  return <StatusPill status={value} />;
}

function ErrorBox({ message }: { message: string }) {
  return message ? <ErrorState message={message} /> : null;
}

function EvidenceCard({
  evidence,
  selected,
  openPassage,
}: {
  evidence: Evidence;
  selected: number | null;
  openPassage: (id: string) => void;
}) {
  return (
    <SectionCard className=" evidence" id={`evidence-${evidence.id}`}>
      <div className="row">
        <h3>{evidence.service || evidence.source.replaceAll("_", " ")}</h3>
        <Badge value={evidence.availability} />
      </div>
      <p className="small muted">
        {evidence.source} · {date(evidence.collected_at)} ·{" "}
        {evidence.data_origin || "guidance"}
      </p>
      {evidence.error && <ErrorBox message={evidence.error} />}
      {evidence.truncated && (
        <p className="notice">
          This evidence is truncated. Missing records may affect the conclusion.
        </p>
      )}
      {evidence.records?.map((record, index) => (
        <div
          key={index}
          className={`log ${selected === index ? "highlight" : ""}`}
        >
          <div className="row small">
            <strong>
              #{index} · {record.level} {record.status_code || ""}
            </strong>
            <span className="muted">{date(record.timestamp)}</span>
          </div>
          <p>{record.message}</p>
          <div className="small mono muted">
            {record.request_id && `request ${record.request_id}`}
            {record.dependency && ` · dependency ${record.dependency}`}
          </div>
        </div>
      ))}
      {evidence.records?.length === 0 && (
        <p className="muted">
          No records returned. Check source availability and window.
        </p>
      )}
      {evidence.hits?.map((passage) => (
        <div key={passage.id} className="passage">
          <button
            className="text-button"
            onClick={() => openPassage(passage.id)}
          >
            {passage.heading} ↗
          </button>
          <p className="preserve">{passage.body}</p>
          <p className="small muted">
            {passage.source} · lines {passage.line_start}–{passage.line_end}
          </p>
        </div>
      ))}
      {evidence.hits?.length === 0 && (
        <p className="muted">No guidance retrieved.</p>
      )}
      {evidence.revision && (
        <p className="small mono muted">
          Revision {evidence.revision.slice(0, 16)}
        </p>
      )}
      <details>
        <summary>Stored evidence JSON</summary>
        <pre>{JSON.stringify(evidence, null, 2)}</pre>
      </details>
    </SectionCard>
  );
}

function Detail({ id }: { id: string }) {
  const [archiveRevision, setArchiveRevision] = useState(0);
  const [data, setData] = useState<Investigation | null>(null);
  const [events, setEvents] = useState<ProgressEvent[]>([]);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("report");
  const [busy, setBusy] = useState(false);
  const [selected, setSelected] = useState<Reference | null>(null);
  const [passage, setPassage] = useState<Passage | null>(null);
  const [passageError, setPassageError] = useState("");
  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout>;
    let cursor = 0;
    let stream: EventSource | null = null;
    let streamAttempted = false;
    let streamOpen = false;
    setData(null);
    setEvents([]);
    setError("");
    setTab("report");
    setSelected(null);
    setPassage(null);
    const controller = new AbortController();
    function mergeEvents(items: ProgressEvent[]) {
      cursor = Math.max(cursor, ...items.map((item) => item.id));
      setEvents((old) =>
        [
          ...old,
          ...items.filter((event) => !old.some((item) => item.id === event.id)),
        ].sort((a, b) => a.id - b.id),
      );
    }
    function stopStream() {
      streamOpen = false;
      stream?.close();
    }
    function startStream() {
      if (streamAttempted || typeof EventSource === "undefined") return;
      streamAttempted = true;
      stream = new EventSource(
        `/api/investigations/${encodeURIComponent(id)}/events/stream?after=${cursor}`,
      );
      stream.onopen = () => {
        streamOpen = true;
      };
      stream.addEventListener("progress", (message) => {
        if (!active) return;
        try {
          const item = JSON.parse(
            (message as MessageEvent).data,
          ) as ProgressEvent;
          if (
            !Number.isSafeInteger(item.id) ||
            item.id < 1 ||
            typeof item.kind !== "string" ||
            typeof item.message !== "string" ||
            typeof item.created_at !== "number"
          )
            throw new Error("Invalid progress event");
          mergeEvents([item]);
        } catch {
          stopStream();
        }
      });
      stream.addEventListener("complete", stopStream);
      stream.addEventListener("stream_error", stopStream);
      stream.onerror = stopStream; // Existing bounded polling takes over after failure.
    }
    async function refresh() {
      try {
        const usedStream = streamOpen;
        const [next, polled] = await Promise.all([
          api<Investigation>(`/api/investigations/${encodeURIComponent(id)}`, {
            signal: controller.signal,
          }),
          usedStream
            ? Promise.resolve({ items: [] as ProgressEvent[] })
            : api<{ items: ProgressEvent[] }>(
                `/api/investigations/${encodeURIComponent(id)}/events?after=${cursor}`,
                { signal: controller.signal },
              ),
        ]);
        // A terminal status may arrive before the last stream frame; drain saved events.
        const progress =
          usedStream && terminal.has(next.status)
            ? await api<{ items: ProgressEvent[] }>(
                `/api/investigations/${encodeURIComponent(id)}/events?after=${cursor}`,
                { signal: controller.signal },
              )
            : polled;
        if (!active) return;
        setData(next);
        setError("");
        mergeEvents(progress.items);
        if (terminal.has(next.status)) stopStream();
        else startStream();
        // Drain all event pages before stopping after a terminal result.
        if (!terminal.has(next.status) || progress.items.length === 100)
          timer = setTimeout(refresh, 1500);
      } catch (e) {
        if (!active) return;
        setError((e as Error).message);
        timer = setTimeout(refresh, 4000);
      }
    }
    void refresh();
    return () => {
      active = false;
      controller.abort();
      stopStream();
      clearTimeout(timer);
    };
  }, [id]);
  async function cancel() {
    setBusy(true);
    try {
      await api(`/api/investigations/${encodeURIComponent(id)}/cancel`, {
        method: "POST",
      });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function openPassage(passageId: string) {
    if (!/^[a-f0-9]{64}$/.test(passageId)) return;
    setPassageError("");
    try {
      setPassage(
        await api<Passage>(
          `/api/knowledge/passages/${passageId}?application=${encodeURIComponent(data?.incident.application || "shopping-demo")}`,
        ),
      );
    } catch (e) {
      setPassageError((e as Error).message);
    }
  }
  function reference(ref: Reference) {
    setSelected(ref);
    setTab("evidence");
    setTimeout(
      () =>
        document
          .getElementById(`evidence-${ref.evidence_id}`)
          ?.scrollIntoView({ behavior: "smooth", block: "start" }),
      0,
    );
  }
  function reviewFieldLabel(field: string) {
    if (field === "summary") return "Summary";
    const match = /^(observations|hypotheses)\.(\d+)$/.exec(field);
    if (!match) return "Report field";
    return `${match[1] === "observations" ? "Observation" : "Hypothesis"} ${Number(match[2]) + 1}`;
  }
  function refs(values: Reference[] = []) {
    return (
      <span className="references">
        {values.map((ref, index) => (
          <button key={index} onClick={() => reference(ref)}>
            Log #{ref.record_index} · {ref.evidence_id.slice(0, 6)}
          </button>
        ))}
      </span>
    );
  }
  if (!data)
    return (
      <section className="detail ds-page">
        <PageHeader
          title="Investigation"
          subtitle="Saved report, evidence and activity."
        />
        <ErrorBox message={error} />
        {!error && <LoadingSkeleton label="Loading investigation" />}
      </section>
    );
  const report = data.report;
  return (
    <section className="detail ds-page">
      <PageHeader
        title={data.incident.title}
        subtitle={`${data.incident.application || "shopping-demo"} · ${data.incident.service} · ${data.incident.environment} · ${data.incident.release}`}
        action={
          <StatusPill
            status={
              data.status === "complete" && report?.mode === "evidence_report"
                ? "Evidence ready"
                : data.status
            }
          />
        }
      />
      <div className="ds-detail-grid">
        <div className="ds-detail-main">
          <SectionCard title="Reported symptom">
            <p className="preserve">{data.incident.description}</p>
          </SectionCard>
          <div className="ds-detail-actions">
            <button onClick={() => download(data, `investigation-${id}.json`)}>
              Export JSON
            </button>
            {!terminal.has(data.status) && (
              <button className="danger" disabled={busy} onClick={cancel}>
                {busy ? "Cancelling…" : "Cancel"}
              </button>
            )}
          </div>
          <ErrorBox message={error} />
          <ErrorBox message={passageError} />
          <nav className="tabs ds-tabs" aria-label="Investigation views">
            {["report", "evidence", "timeline"].map((value) => (
              <button
                key={value}
                aria-current={tab === value ? "page" : undefined}
                className={tab === value ? "active" : ""}
                onClick={() => setTab(value)}
              >
                {value}
                {value === "evidence" && ` (${data.evidence.length})`}
              </button>
            ))}
          </nav>
          {tab === "report" &&
            (!report ? (
              <SectionCard>
                {terminal.has(data.status) ? (
                  <EmptyState
                    message="No report was completed."
                    action={
                      <Button
                        variant="outline"
                        onClick={() => setTab("timeline")}
                      >
                        View timeline
                      </Button>
                    }
                  />
                ) : (
                  <LoadingSkeleton label="Collecting evidence" />
                )}
              </SectionCard>
            ) : (
              <>
                <SectionCard className=" summary-card">
                  <div className="row">
                    <h2>
                      <Icon name="spark" size={18} />{" "}
                      {report.mode === "evidence_report"
                        ? "Evidence report"
                        : "Investigation summary"}
                    </h2>
                    {report.mode === "evidence_report" ? (
                      <Badge
                        value={
                          report.analysis_status === "disabled"
                            ? "AI analysis off"
                            : "AI analysis unavailable"
                        }
                      />
                    ) : report.mode === "agent_partial" ? (
                      <Badge value="Partial report" />
                    ) : (
                      report.conclusion && <Badge value={report.conclusion} />
                    )}
                  </div>
                  {report.mode === "agent_partial" && (
                    <p className="small muted" role="note">
                      The AI report did not complete. Collected evidence is
                      still available; the job status does not establish a
                      completed diagnosis.
                    </p>
                  )}
                  {report.mode === "evidence_report" && (
                    <p className="small muted" role="note">
                      {report.analysis_status === "disabled"
                        ? "AI analysis is off. These are code-generated observations, not a diagnosis."
                        : "AI analysis did not complete. The collected evidence, timeline and runbooks below remain available; no AI diagnosis was accepted."}
                    </p>
                  )}
                  {report.analysis_error?.http_status && (
                    <p className="small muted">
                      AI service returned HTTP{" "}
                      {report.analysis_error.http_status}
                      {report.analysis_error.provider_code
                        ? ` (${report.analysis_error.provider_code})`
                        : ""}
                      .
                    </p>
                  )}
                  <p className="preserve">{report.summary}</p>
                  <p className="small muted">
                    {report.mode?.replaceAll("_", " ")} ·{" "}
                    {report.provider_origin || "evidence collection"}
                    {report.model && ` · ${report.model}`}
                  </p>
                  {report.usage && (
                    <div className="ds-detail-stats">
                      <StatCard
                        className="ov:border-0 ov:shadow-none ds-stat-inline"
                        label="Model calls"
                        value={report.usage.model_calls}
                      />
                      <StatCard
                        className="ov:border-0 ov:shadow-none ds-stat-inline"
                        label="Tool attempts"
                        value={report.usage.tool_calls_started}
                      />
                      <StatCard
                        className="ov:border-0 ov:shadow-none ds-stat-inline"
                        label="Reported tokens"
                        value={
                          report.usage.unknown_model_outcomes
                            ? "Unknown"
                            : report.usage.model_tokens.toLocaleString()
                        }
                      />
                    </div>
                  )}
                </SectionCard>
                {!!report.collection_summary?.length && (
                  <SectionCard title="Sources collected">
                    {report.collection_summary.map((source) => (
                      <div className="claim" key={source.evidence_id}>
                        <div className="row">
                          <ServiceChip>{source.service}</ServiceChip>
                          <Badge value={source.availability} />
                        </div>
                        <p className="small muted">
                          {source.records} log{" "}
                          {source.records === 1 ? "record" : "records"} ·{" "}
                          {source.passages} runbook{" "}
                          {source.passages === 1 ? "passage" : "passages"}
                          {source.truncated ? " · Truncated" : ""}
                        </p>
                      </div>
                    ))}
                  </SectionCard>
                )}
                {!!report.evidence_timeline?.length && (
                  <SectionCard title="Evidence timeline">
                    {report.evidence_timeline.map((entry, index) => (
                      <div className="claim" key={index}>
                        <p className="small muted">
                          {entry.timestamp
                            ? date(entry.timestamp)
                            : "Timestamp unavailable"}{" "}
                          · {entry.level || "Event"}
                        </p>
                        <p>
                          <ServiceChip>{entry.service}</ServiceChip>
                          {entry.status_code != null
                            ? ` · HTTP ${entry.status_code}`
                            : ""}
                          {entry.dependency
                            ? ` · Dependency ${entry.dependency}`
                            : ""}
                        </p>
                        {entry.duration_ms != null && (
                          <p className="small muted">
                            Measured duration:{" "}
                            {entry.duration_ms.toLocaleString()} ms
                          </p>
                        )}
                        {entry.request_id && (
                          <p className="small muted">
                            <code>{entry.request_id}</code>
                          </p>
                        )}
                        {refs([entry.reference])}
                      </div>
                    ))}
                    {!!report.timeline_omitted_records && (
                      <p className="small muted">
                        {report.timeline_omitted_records} additional records are
                        available in the evidence view.
                      </p>
                    )}
                  </SectionCard>
                )}
                {!!report.review_flags?.length && (
                  <SectionCard title="Review findings">
                    <p className="small muted">
                      These automated hints need evidence review. They do not
                      establish whether the report is correct.
                    </p>
                    {report.review_flags.map((flag, index) => (
                      <div className="claim" key={index}>
                        <p className="small muted">
                          {reviewFieldLabel(flag.field)}
                        </p>
                        <p>{flag.message}</p>
                      </div>
                    ))}
                  </SectionCard>
                )}
                {!!report.observations?.length && (
                  <SectionCard className="">
                    <h2>
                      {report.mode === "agent_partial"
                        ? "Retained observations"
                        : "Observed facts"}
                    </h2>
                    {report.observations.map((claim, index) => (
                      <div className="claim" key={index}>
                        <p>{claim.text}</p>
                        {refs(claim.references)}
                      </div>
                    ))}
                  </SectionCard>
                )}
                {!!report.hypotheses?.length && (
                  <SectionCard className="">
                    <h2>Hypotheses to review</h2>
                    {report.hypotheses.map((hypothesis, index) => (
                      <div className="claim" key={index}>
                        <ServiceChip>{hypothesis.service}</ServiceChip>
                        <p>{hypothesis.explanation}</p>
                        <div className="small muted">Supporting evidence</div>
                        {refs(hypothesis.supporting)}
                        {!!hypothesis.contradicting.length && (
                          <>
                            <div className="small muted">
                              Contradicting evidence
                            </div>
                            {refs(hypothesis.contradicting)}
                          </>
                        )}
                      </div>
                    ))}
                  </SectionCard>
                )}
                <div className="two">
                  {[
                    ["Missing evidence", report.missing_evidence],
                    ["Suggested checks", report.suggested_checks],
                  ].map(([title, values]) => (
                    <SectionCard className="" key={title as string}>
                      <h2>{title as string}</h2>
                      {title === "Suggested checks" &&
                        Boolean(report.model) && (
                          <p className="small muted">
                            Review suggestions before acting. Replaying requests
                            can change application data.
                          </p>
                        )}
                      <ul>
                        {((values as string[]) || []).map((value, index) => (
                          <li key={index}>{value}</li>
                        ))}
                      </ul>
                      {!((values as string[]) || []).length && (
                        <EmptyState
                          message="None listed."
                          action={
                            <Button
                              variant="outline"
                              onClick={() => setTab("evidence")}
                            >
                              View evidence
                            </Button>
                          }
                        />
                      )}
                    </SectionCard>
                  ))}
                </div>
                {!!report.runbook_references?.length && (
                  <SectionCard className="">
                    <h2>
                      {report.mode === "evidence_report"
                        ? "Retrieved guidance"
                        : "Referenced guidance"}
                    </h2>
                    {report.runbook_references.map((ref, index) => (
                      <button
                        className="citation"
                        key={index}
                        onClick={() => openPassage(ref.passage_id)}
                      >
                        {report.retrieved_guidance?.find(
                          (item) => item.id === ref.passage_id,
                        )?.heading ||
                          `Passage ${ref.passage_id.slice(0, 12)}`}{" "}
                        ↗
                      </button>
                    ))}
                  </SectionCard>
                )}
                <SectionCard className="">
                  <h2>Provenance & limitations</h2>
                  <ul>
                    {report.limitations?.map((value, index) => (
                      <li key={index}>{value}</li>
                    ))}
                  </ul>
                  <p className="small muted">
                    Stop reason: {report.termination_reason || "not recorded"} ·
                    Attempt {data.attempts}
                  </p>
                  {report.knowledge_revision && (
                    <p className="small mono muted">
                      Knowledge {report.knowledge_revision} ·{" "}
                      {report.retrieval_profile}
                    </p>
                  )}
                  <details>
                    <summary>Stored report JSON</summary>
                    <pre>{JSON.stringify(report, null, 2)}</pre>
                  </details>
                </SectionCard>
              </>
            ))}
          {tab === "evidence" && (
            <>
              {!data.evidence.length && (
                <SectionCard>
                  <EmptyState
                    message="No evidence collected yet."
                    action={
                      <Button
                        variant="outline"
                        onClick={() => setTab("timeline")}
                      >
                        View timeline
                      </Button>
                    }
                  />
                </SectionCard>
              )}
              {data.evidence.map((evidence) => (
                <EvidenceCard
                  key={evidence.id}
                  evidence={evidence}
                  selected={
                    selected?.evidence_id === evidence.id
                      ? selected.record_index
                      : null
                  }
                  openPassage={openPassage}
                />
              ))}
            </>
          )}
          {tab === "timeline" && (
            <SectionCard className="">
              <h2>Persisted activity</h2>
              <p className="muted small">
                Saved worker events, streamed live with polling fallback.
              </p>
              <ol className="timeline">
                {events.map((event) => (
                  <li key={event.id}>
                    <div className="row">
                      <strong>{statusLabel(event.kind)}</strong>
                      <time>{date(event.created_at)}</time>
                    </div>
                    <p>{event.message}</p>
                  </li>
                ))}
              </ol>
              {!events.length && (
                <EmptyState
                  message="No saved events are available."
                  action={
                    <Button variant="outline" onClick={() => setTab("report")}>
                      View report
                    </Button>
                  }
                />
              )}
            </SectionCard>
          )}
          {terminal.has(data.status) && (
            <>
              <SharingExport
                key={id}
                id={id}
                archived={() => setArchiveRevision((old) => old + 1)}
              />
              <ArtifactPanel key={`${id}-${archiveRevision}`} id={id} />
            </>
          )}
        </div>
        <aside className="ds-detail-sidebar">
          <SectionCard title="Case details">
            <dl className="ds-metadata">
              <dt>Case ID</dt>
              <dd className="mono">{id}</dd>
              <dt>Job status</dt>
              <dd>
                <StatusPill status={data.status} />
              </dd>
              <dt>Application</dt>
              <dd>{data.incident.application || "shopping-demo"}</dd>
              <dt>Service</dt>
              <dd>
                <ServiceChip>{data.incident.service}</ServiceChip>
              </dd>
              <dt>Environment</dt>
              <dd>{data.incident.environment}</dd>
              <dt>Release</dt>
              <dd className="mono">{data.incident.release}</dd>
              <dt>Observation window</dt>
              <dd>
                {date(data.incident.starts_at)}
                <br />
                {date(data.incident.ends_at)}
              </dd>
              <dt>Attempt</dt>
              <dd>{data.attempts}</dd>
              {report?.knowledge_revision && (
                <>
                  <dt>Knowledge revision</dt>
                  <dd className="mono">{report.knowledge_revision}</dd>
                </>
              )}
            </dl>
          </SectionCard>
        </aside>
      </div>
      {passage && (
        <div className="overlay">
          <section
            className="modal passage-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="passage-title"
          >
            <div className="row">
              <h2 id="passage-title">{passage.heading}</h2>
              <button
                aria-label="Close passage"
                onClick={() => setPassage(null)}
              >
                ×
              </button>
            </div>
            <p className="small muted">
              {passage.source} · lines {passage.line_start}–{passage.line_end}
            </p>
            <pre className="passage-body">{passage.body}</pre>
            <p className="small mono muted">Immutable passage {passage.id}</p>
          </section>
        </div>
      )}
    </section>
  );
}

createRoot(document.getElementById("root")!).render(
  <App
    renderDetail={(id) => <Detail key={id} id={id} />}
    renderNewIncident={(close, created) => (
      <NewIncident close={close} created={created} />
    )}
  />,
);
