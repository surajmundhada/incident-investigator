import { SectionCard } from "./components/workspace";
import { useState } from "react";
import { api } from "./api";

type Options = {
  omit_incident_text: boolean;
  omit_log_messages: boolean;
  omit_runbook_content: boolean;
};
type Preview = {
  content: string;
  checksum: string;
  size: number;
  options: Options;
  warning: string;
  archive_available: boolean;
};

export function SharingExport({
  id,
  archived,
}: {
  id: string;
  archived: () => void;
}) {
  const [options, setOptions] = useState<Options>({
    omit_incident_text: true,
    omit_log_messages: false,
    omit_runbook_content: true,
  });
  const [preview, setPreview] = useState<Preview | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [reviewed, setReviewed] = useState(false);
  const path = `/api/investigations/${encodeURIComponent(id)}`;

  async function prepare() {
    setBusy(true);
    setPreview(null);
    setReviewed(false);
    setMessage("");
    try {
      setPreview(
        await api<Preview>(`${path}/sharing-preview`, {
          method: "POST",
          body: JSON.stringify(options),
        }),
      );
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function deliver(archive: boolean) {
    if (!preview || !reviewed) return;
    setBusy(true);
    setMessage("");
    const body = JSON.stringify({
      options: preview.options,
      expected_checksum: preview.checksum,
    });
    try {
      if (archive) {
        await api(`${path}/sharing-archive`, { method: "POST", body });
        archived();
        setMessage("Sharing copy queued for the configured archive storage.");
      } else {
        const response = await fetch(`${path}/sharing-download`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body,
        });
        if (!response.ok) {
          const error = await response.json().catch(() => null);
          throw new Error(
            error?.detail || "Download failed. Preview the sharing copy again.",
          );
        }
        const url = URL.createObjectURL(await response.blob());
        const anchor = document.createElement("a");
        anchor.href = url;
        anchor.download = `investigation-${id}-sanitized.json`;
        anchor.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
    } catch (e) {
      setMessage((e as Error).message);
      setReviewed(false);
    } finally {
      setBusy(false);
    }
  }

  return (
    <SectionCard aria-label="Sharing export">
      <h2>Prepare a sharing copy</h2>
      <p className="small muted">
        Creates a separate copy with recognized credentials redacted. Original
        evidence is unchanged. Unrecognized secrets and personal details may
        remain.
      </p>
      {(
        [
          ["omit_incident_text", "Omit incident title and description"],
          ["omit_log_messages", "Omit log messages"],
          ["omit_runbook_content", "Omit runbook passage bodies"],
        ] as const
      ).map(([key, label]) => (
        <label key={key} className="sharing-option">
          <input
            type="checkbox"
            checked={options[key]}
            disabled={busy}
            onChange={(e) => {
              setOptions({ ...options, [key]: e.target.checked });
              setPreview(null);
              setReviewed(false);
              setMessage("");
            }}
          />{" "}
          {label}
        </label>
      ))}
      <button disabled={busy} onClick={() => void prepare()}>
        Preview sharing copy
      </button>
      {preview && (
        <>
          <p className="small muted">
            {preview.warning} Omitted text can limit verification of citations.
          </p>
          <details open>
            <summary>
              Export contents · {(preview.size / 1024).toFixed(1)} KB
            </summary>
            <pre className="sharing-preview">{preview.content}</pre>
          </details>
          <label className="sharing-option">
            <input
              type="checkbox"
              checked={reviewed}
              disabled={busy}
              onChange={(e) => setReviewed(e.target.checked)}
            />{" "}
            I reviewed this copy for sensitive information.
          </label>
          <div className="actions">
            <button
              disabled={busy || !reviewed}
              onClick={() => void deliver(false)}
            >
              Download sharing copy
            </button>
            <button
              disabled={busy || !reviewed || !preview.archive_available}
              onClick={() => void deliver(true)}
            >
              Archive sharing copy
            </button>
          </div>
          {!preview.archive_available && (
            <p className="small muted">
              Archive storage is not configured. You can still download this
              copy.
            </p>
          )}
        </>
      )}
      {message && (
        <p role="status" className="small">
          {message}
        </p>
      )}
    </SectionCard>
  );
}
