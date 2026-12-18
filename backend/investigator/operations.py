"""Database-backed operator observations; no source/Redis/provider probes."""

import logging
import threading
import time
import uuid
from contextlib import contextmanager

from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError

from .models import Artifact, Investigation, Job, RuntimeHeartbeat

logger = logging.getLogger(__name__)


class RuntimePulse:
    def __init__(self, sessions, component):
        if component not in {"worker", "uploader", "indexer"}:
            raise ValueError("Unknown runtime component")
        self.sessions, self.component = sessions, component
        self.id, self.started_at = uuid.uuid4().hex, time.time()

    def record(self, *, stopped=False, now=None):
        try:
            with self.sessions.begin() as db:
                if db.bind.dialect.name == "postgresql":
                    db.execute(text("SET LOCAL statement_timeout = '2s'"))
                    db.execute(text("SET LOCAL lock_timeout = '1s'"))
                db.merge(
                    RuntimeHeartbeat(
                        id=self.id,
                        component=self.component,
                        started_at=self.started_at,
                        last_seen=time.time() if now is None else now,
                        stopped=stopped,
                    )
                )
            return True
        except SQLAlchemyError:
            logger.warning(
                "Runtime heartbeat unavailable; core job ownership remains authoritative"
            )
            return False


@contextmanager
def runtime_pulse(sessions, component):
    pulse = RuntimePulse(sessions, component)
    stop = threading.Event()
    pulse.record()

    def beat():
        while not stop.wait(5):
            pulse.record()

    thread = threading.Thread(target=beat, daemon=True, name=f"{component}-pulse")
    thread.start()
    try:
        yield pulse
    finally:
        stop.set()
        thread.join(timeout=2)
        # Avoid a late stopped marker racing a still-blocked heartbeat write.
        if not thread.is_alive():
            pulse.record(stopped=True)


def operations_snapshot(repo, *, now=None):
    now = time.time() if now is None else now
    with repo.sessions() as db:
        if db.bind.dialect.name == "postgresql":
            db.execute(text("SET LOCAL statement_timeout = '3s'"))
        states = {state: 0 for state in ["queued", "running", "complete", "failed", "cancelled"]}
        states.update(
            dict(
                db.execute(
                    select(Investigation.status, func.count()).group_by(Investigation.status)
                ).all()
            )
        )
        oldest = db.scalar(select(func.min(Job.created_at)).where(Job.status == "queued"))
        stale = db.scalar(
            select(func.count())
            .select_from(Job)
            .where(Job.status == "running", Job.lease_until < now)
        )
        archive_states = {state: 0 for state in ["pending_upload", "available", "failed"]}
        archive_states.update(
            dict(db.execute(select(Artifact.status, func.count()).group_by(Artifact.status)).all())
        )
        archive_oldest = db.scalar(
            select(func.min(Artifact.created_at)).where(Artifact.status == "pending_upload")
        )
        recent = Investigation.updated_at >= now - 86400
        reason = Investigation.report["termination_reason"].as_string()
        provider_stops = db.scalar(
            select(func.count())
            .select_from(Investigation)
            .where(
                recent,
                reason.in_(
                    [
                        "provider_timeout",
                        "provider_transport_error",
                        "provider_rate_limited",
                        "provider_request_failed",
                        "provider_response_limit",
                        "invalid_provider_response",
                        "missing_or_invalid_usage",
                        "invalid_model_action",
                    ]
                ),
            )
        )
        unknown_stops = db.scalar(
            select(func.count())
            .select_from(Investigation)
            .where(recent, reason == "interrupted_model_outcome_unknown")
        )
        mean_duration = db.scalar(
            select(func.avg(Investigation.updated_at - Investigation.created_at)).where(
                recent,
                Investigation.status == "complete",
                Investigation.updated_at >= Investigation.created_at,
            )
        )
        beats = list(
            db.scalars(
                select(RuntimeHeartbeat)
                .where(RuntimeHeartbeat.last_seen >= now - 86400)
                .order_by(RuntimeHeartbeat.last_seen.desc())
                .limit(50)
            )
        )
        beat_count = db.scalar(
            select(func.count())
            .select_from(RuntimeHeartbeat)
            .where(RuntimeHeartbeat.last_seen >= now - 86400)
        )
    return {
        "sampled_at": now,
        "scope": "shared local database observations; process heartbeat freshness is not readiness",
        "investigations": states,
        "oldest_queued_seconds": None if oldest is None else max(0, now - oldest),
        "expired_running_leases": stale,
        "archives": archive_states,
        "oldest_pending_archive_seconds": None
        if archive_oldest is None
        else max(0, now - archive_oldest),
        "provider_or_protocol_stops_24h": provider_stops,
        "unknown_model_stops_24h": unknown_stops,
        "mean_completed_duration_seconds_24h": mean_duration,
        "limits": {
            "max_pending": repo.settings.admission_max_pending,
            "new_per_minute": repo.settings.admission_per_minute,
        },
        "heartbeats": [
            {
                "id": row.id,
                "component": row.component,
                "last_seen": row.last_seen,
                "age_seconds": max(0, now - row.last_seen),
                "state": "stopped"
                if row.stopped
                else "recent"
                if now - row.last_seen <= 20
                else "stale",
            }
            for row in beats
        ],
        "heartbeat_window_seconds": 86400,
        "heartbeats_truncated": beat_count > len(beats),
    }
