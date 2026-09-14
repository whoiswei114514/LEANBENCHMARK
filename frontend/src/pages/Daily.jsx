import React, { useState } from "react";
import { ArrowUpRight, CalendarClock, CheckCircle2, Clock3, Sparkles } from "lucide-react";
import { useWorkspace } from "../App.jsx";
import { Button, Empty, ErrorNotice, ExpandButton, PageHeader, RefreshButton, ResourceBoundary, SectionHeader, Status, SuccessNotice } from "../components.jsx";
import { api } from "../lib/api.js";
import { asList, date, label, number } from "../lib/format.js";
import { useResource } from "../lib/hooks.js";

export default function Daily() {
  const resource = useResource("/api/daily", 8000);
  const settings = useResource("/api/settings", 0);
  const { overview } = useWorkspace();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [expanded, setExpanded] = useState(null);
  const jobs = asList(resource.data, "jobs");
  async function generate() {
    setBusy(true); setError(""); setSuccess("");
    try {
      await api("/api/daily/run", { method: "POST" });
      setSuccess("Daily generation queued.");
      resource.refresh(); overview.refresh();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }
  return <>
    <PageHeader eyebrow="CORPUS AUTOMATION" title="Daily generation"
      subtitle="Exercise generation and arXiv discovery"
      actions={<><RefreshButton resource={resource} /><Button variant="primary" icon={Sparkles} busy={busy} onClick={generate}>Generate now</Button></>} />
    <ErrorNotice message={error} /><SuccessNotice message={success} />
    <ErrorNotice message={settings.error} onRetry={settings.refresh} />
    <div className="stats-band">
      <div className="stat"><div className="stat-label"><CalendarClock size={16} />Daily schedule</div>
        <div className="stat-value stat-text">{settings.data ? settings.data.daily_enabled ? `${String(settings.data.daily_hour_utc).padStart(2, "0")}:00` : "Paused" : "-"}</div>
        <div className="stat-foot">{settings.data?.daily_enabled ? "UTC" : "Automatic generation disabled"}</div></div>
      <div className="stat"><div className="stat-label"><Clock3 size={16} />Active jobs</div><div className="stat-value">{number(jobs.filter((job) => ["running", "pending", "queued"].includes(job.status)).length)}</div><div className="stat-foot">Queued or running</div></div>
      <div className="stat"><div className="stat-label"><CheckCircle2 size={16} />Completed jobs</div><div className="stat-value">{number(jobs.filter((job) => ["completed", "completed_with_errors"].includes(job.status)).length)}</div><div className="stat-foot">Including jobs with partial errors</div></div>
    </div>
    <section className="page-section">
      <SectionHeader title="Generation jobs" count={jobs.length} actions={<a className="text-link" href="#/settings">Schedule settings<ArrowUpRight size={15} /></a>} />
      <ResourceBoundary resource={resource} label="Loading generation jobs">
        {!jobs.length ? <Empty icon={Sparkles} title="No generation jobs" detail="No generation jobs have been recorded." />
          : <div className="job-list">{jobs.map((job, index) => <article className="job-row" key={job.id || index}>
            <div className="job-heading"><span className="file-glyph"><Sparkles size={18} /></span>
              <div className="job-title"><strong>{job.title || label(job.kind || job.type || "daily_generation")}</strong><span className="cell-secondary monospace">{job.id || `Job ${index + 1}`}</span></div>
              <Status value={job.status} /><time className="muted">{date(job.created_at || job.started_at)}</time>
              <ExpandButton expanded={expanded === job.id} onClick={() => setExpanded(expanded === job.id ? null : job.id)}
                label={`${expanded === job.id ? "Collapse" : "Expand"} job ${job.id}`} />
            </div>
            {expanded === job.id && <div className="job-detail">
              <dl className="metadata-grid"><div><dt>Started</dt><dd>{date(job.started_at || job.created_at)}</dd></div><div><dt>Finished</dt><dd>{date(job.finished_at || job.completed_at)}</dd></div>
                <div><dt>Tasks added</dt><dd>{number(job.added?.length ?? 0)}</dd></div>
                <div><dt>Trigger</dt><dd>{job.scheduled ? "Scheduled" : "Manual"}</dd></div>
                {job.source_id && <div><dt>Source</dt><dd><a href={`#/sources/${encodeURIComponent(job.source_id)}`}>{job.source_id}</a></dd></div>}
                {job.tier && <div><dt>Difficulty</dt><dd>{label(job.tier)}</dd></div>}</dl>
              {job.error && <ErrorNotice message={typeof job.error === "string" ? job.error : JSON.stringify(job.error)} />}
              {job.errors?.map((failure, errorIndex) => <ErrorNotice key={errorIndex} message={`${failure.stage}: ${failure.error}`} />)}
              {job.added?.length > 0 && <div className="generated-tasks"><h3>Added tasks</h3><ul>{job.added.map((id) =>
                <li key={id}><a href={`#/tasks/${encodeURIComponent(id)}`}>{id}<ArrowUpRight size={13} /></a></li>)}</ul></div>}
              {job.message && <p className="prose-text">{job.message}</p>}
              {job.result && <pre className="job-result" tabIndex={0}>{typeof job.result === "string" ? job.result : JSON.stringify(job.result, null, 2)}</pre>}
              {job.log && <pre className="job-result" tabIndex={0}>{Array.isArray(job.log) ? job.log.join("\n") : String(job.log)}</pre>}
            </div>}
          </article>)}</div>}
      </ResourceBoundary>
    </section>
  </>;
}
