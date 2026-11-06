import React, { useState } from "react";
import { AlertCircle, Ban, CheckCircle2, Download, FlaskConical, Play, ShieldCheck } from "lucide-react";
import { useWorkspace } from "../App.jsx";
import {
  Attempts, Button, CodeBlock, Empty, ErrorNotice, ExpandButton, Field, GateVerdicts, Modal,
  PageHeader, RefreshButton, ResourceBoundary, RunTable, SearchField, SectionHeader, Status, TierBadge,
} from "../components.jsx";
import { api, downloadJson } from "../lib/api.js";
import { asList, date, label, number } from "../lib/format.js";
import { navigate, useResource } from "../lib/hooks.js";

export function NewRunModal({ taskIds = [], onClose }) {
  const { overview, tiers } = useWorkspace();
  const [mode, setMode] = useState(taskIds.length ? "smoke" : "full");
  const [seed, setSeed] = useState(42);
  const [attempts, setAttempts] = useState(3);
  const [tokens, setTokens] = useState(4096);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const shortage = tiers.filter((tier) => (Number(tier.full_ready) || 0) < tier.quota);
  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      const run = await api("/api/runs", {
        method: "POST",
        body: { mode, seed: Number(seed), max_attempts: Number(attempts), max_tokens: Number(tokens), ...(taskIds.length ? { task_ids: taskIds } : {}) },
      });
      if (!run?.id) throw new Error("The server did not return a run identifier.");
      overview.refresh(); onClose(); navigate(`/runs/${encodeURIComponent(run.id)}`);
    } catch (failure) { setError(failure.message); setBusy(false); }
  }
  return <Modal title="New benchmark run" onClose={onClose} busy={busy}>
    <form onSubmit={submit}>
      <div className="modal-body">
        <ErrorNotice message={error} />
        <fieldset className="mode-fieldset" disabled={busy}><legend>Evaluation mode</legend>
          <div className="mode-control">
            <label className={mode === "full" ? "selected" : ""}><input type="radio" name="run-mode" value="full" checked={mode === "full"} disabled={taskIds.length > 0} onChange={() => setMode("full")} /><span><strong>Full benchmark</strong><small>{number(overview.data?.full_count ?? 246)} tasks / {number(overview.data?.max_score ?? 1230)} points</small></span></label>
            <label className={mode === "smoke" ? "selected" : ""}><input type="radio" name="run-mode" value="smoke" checked={mode === "smoke"} onChange={() => setMode("smoke")} /><span><strong>Smoke test</strong><small>Noncomparable</small></span></label>
          </div>
        </fieldset>
        {taskIds.length > 0 && <div className="notice neutral"><FlaskConical size={17} />{taskIds.length} selected tasks</div>}
        {mode === "smoke" && <div className="notice warning"><AlertCircle size={17} /><span>Noncomparable run. Not eligible for full-benchmark ranking.</span></div>}
        {mode === "full" && <>
          <div className="run-quota-grid">{tiers.map((tier) => <div key={tier.id}><span>{tier.label}</span><strong>{tier.quota}<small> x {tier.points} pts</small></strong></div>)}</div>
          {shortage.length > 0 && <div className="notice warning"><AlertCircle size={17} /><span>Insufficient calibrated tasks: {shortage.map((tier) => `${tier.label} (${number(tier.full_ready ?? 0)}/${tier.quota})`).join(", ")}.</span></div>}
        </>}
        <div className="form-grid">
          <Field label="Random seed"><input type="number" required min={Number.MIN_SAFE_INTEGER} max={Number.MAX_SAFE_INTEGER} step={1} value={seed} onChange={(event) => setSeed(event.target.value)} disabled={busy} /></Field>
          <Field label="Maximum attempts"><input type="number" required min={1} max={10} step={1} value={attempts} onChange={(event) => setAttempts(event.target.value)} disabled={busy} /></Field>
          <Field label="Tokens per attempt"><input type="number" required min={256} max={32768} step={1} value={tokens} onChange={(event) => setTokens(event.target.value)} disabled={busy} /></Field>
        </div>
        {taskIds.length > 246 && <ErrorNotice message="A run can include at most 246 selected tasks." />}
      </div>
      <footer className="modal-footer"><Button onClick={onClose} disabled={busy}>Cancel</Button><Button type="submit" variant="primary" icon={Play}
        disabled={taskIds.length > 246 || (mode === "full" && (shortage.length > 0 || !overview.data || Boolean(overview.error)))}
        busy={busy}>Start {mode === "full" ? "benchmark" : "smoke test"}</Button></footer>
    </form>
  </Modal>;
}

export default function Runs() {
  const resource = useResource("/api/runs", 8000);
  const { openNewRun } = useWorkspace();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const runs = asList(resource.data, "runs");
  const filtered = runs.filter((run) => (!status || run.status === status) && `${run.id} ${run.mode}`.toLowerCase().includes(search.toLowerCase()));
  const statuses = [...new Set(runs.map((run) => run.status))].sort();
  return <>
    <PageHeader eyebrow="EVALUATION" title="Benchmark runs" subtitle={`${number(runs.length)} recorded runs`}
      actions={<><RefreshButton resource={resource} /><Button variant="primary" icon={Play} onClick={() => openNewRun()}>New run</Button></>} />
    <div className="filter-bar"><SearchField value={search} onChange={setSearch} label="Search runs" placeholder="Search run ID or mode" />
      <Field label="Run status"><select value={status} onChange={(event) => setStatus(event.target.value)}><option value="">All statuses</option>{statuses.map((value) => <option key={value} value={value}>{label(value)}</option>)}</select></Field>
    </div>
    <ResourceBoundary resource={resource} label="Loading benchmark runs">
      {filtered.length ? <RunTable runs={filtered} /> : <Empty icon={FlaskConical} title="No matching runs" detail={status || search ? "No runs match the current filters." : "No benchmark runs have been recorded."} />}
    </ResourceBoundary>
  </>;
}

function RunItem({ item }) {
  const [expanded, setExpanded] = useState(false);
  return (
    <article className={`run-item ${expanded ? "expanded" : ""}`}>
      <div className="run-item-heading">
        <ExpandButton expanded={expanded} onClick={() => setExpanded(!expanded)} label={`${expanded ? "Collapse" : "Expand"} ${item.title || item.task_id}`} />
        <div className="run-item-name"><a className="table-primary" href={`#/tasks/${encodeURIComponent(item.task_id)}`}>{item.title || item.task_id}</a><span className="cell-secondary monospace">{item.task_id}</span></div>
        <TierBadge tier={item.tier} /><Status value={item.status} />
        <div className="run-item-score"><strong>{number(item.points)}</strong><span>pts</span></div>
      </div>
      <div className="run-item-summary"><GateVerdicts item={item} /><span className="attempt-count">{item.attempts?.length || 0} attempts</span></div>
      {expanded && <div className="run-item-detail">
        {item.task_snapshot?.formal_statement && <CodeBlock code={item.task_snapshot.formal_statement} label="Immutable target" />}
        <Attempts attempts={item.attempts || []} />
        {item.agent_review?.reason && <div className="review-note"><strong>Agent review</strong><p>{item.agent_review.reason}</p></div>}
        {item.agent_review?.error && <ErrorNotice message={`Agent review: ${item.agent_review.error}`} />}
        {item.human_review && <div className="review-note"><strong>Human review / {item.human_review.reviewer_name}</strong><p>{item.human_review.reason}</p></div>}
      </div>}
    </article>
  );
}

export function RunDetail({ id }) {
  const resource = useResource(`/api/runs/${encodeURIComponent(id)}`, 5000);
  const { overview } = useWorkspace();
  const [filter, setFilter] = useState("");
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState(false);
  const run = resource.data;
  const items = run?.items || [];
  const finished = items.filter((item) => !["queued", "running", "awaiting_agent", "awaiting_human"].includes(item.status)).length;
  const cancellable = run && ["queued", "pending", "running"].includes(run.status);
  const statuses = [...new Set(items.map((item) => item.status))].sort();
  const filtered = items.filter((item) => !filter || item.status === filter);

  async function cancel() {
    setBusy(true); setError("");
    try {
      await api(`/api/runs/${encodeURIComponent(id)}/cancel`, { method: "POST" });
      setConfirmCancel(false); resource.refresh(); overview.refresh();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(false); }
  }
  async function exportRun() {
    setExporting(true); setError("");
    try { await downloadJson(`/api/runs/${encodeURIComponent(id)}/export`, `leanbenchmark-${id}.json`); }
    catch (failure) { setError(failure.message); }
    finally { setExporting(false); }
  }
  return <>
    <PageHeader title="Run detail" back={{ href: "#/runs", label: "Benchmark runs" }} subtitle={id}
      actions={<><RefreshButton resource={resource} /><Button icon={Download} disabled={!run} busy={exporting} onClick={exportRun}>Export JSON</Button>
        {cancellable && <Button icon={Ban} variant="danger-quiet" onClick={() => { setError(""); setConfirmCancel(true); }}>Cancel run</Button>}</>} />
    {!confirmCancel && <ErrorNotice message={error} />}
    <ResourceBoundary resource={resource} label="Loading run">
      {run && <>
        <div className="detail-meta"><Status value={run.status} /><span className="muted">{label(run.mode)} run</span><span className="muted">{date(run.created_at)}</span></div>
        {run.mode === "smoke" && <div className="notice warning"><AlertCircle size={17} /><span>Noncomparable smoke run. Excluded from full-benchmark ranking.</span></div>}
        {run.mode === "full" && run.comparable === false && <div className="notice warning"><AlertCircle size={17} /><span>Noncomparable run. Excluded from full-benchmark ranking.</span></div>}
        <div className="stats-band run-stats">
          <div className="stat"><div className="stat-label"><ShieldCheck size={16} />{run.comparable === false || run.mode === "smoke" ? "Observed score" : "Benchmark score"}</div><div className="stat-value">{number(run.score)}<span>/ {number(run.max_score)}</span></div></div>
          <div className="stat"><div className="stat-label"><CheckCircle2 size={16} />Finalized tasks</div><div className="stat-value">{number(finished)}<span>/ {number(items.length)}</span></div></div>
          <div className="stat"><div className="stat-label"><FlaskConical size={16} />Proof attempts</div><div className="stat-value">{number(items.reduce((sum, item) => sum + (item.attempts?.length || 0), 0))}</div></div>
        </div>
        <dl className="metadata-grid run-metadata">
          <div><dt>Solver</dt><dd>{run.model || "-"}</dd></div><div><dt>Reviewer</dt><dd>{run.reviewer_model || "-"}</dd></div>
          <div><dt>Random seed</dt><dd>{run.seed ?? "-"}</dd></div><div><dt>Attempt budget</dt><dd>{run.max_attempts ?? "-"} / {number(run.max_tokens)} tokens</dd></div>
        </dl>
        {run.error && <ErrorNotice message={run.error} />}
        <section className="page-section">
          <SectionHeader title="Task results" count={items.length}
            actions={<Field label="Task status"><select value={filter} onChange={(event) => setFilter(event.target.value)}><option value="">All statuses</option>{statuses.map((status) => <option key={status} value={status}>{label(status)}</option>)}</select></Field>} />
          {filtered.length ? <div className="run-items">{filtered.map((item) => <RunItem key={item.id} item={item} />)}</div>
            : <Empty title="No task results" detail={filter ? "No items match this status." : "Tasks have not been assigned to this run."} />}
        </section>
      </>}
    </ResourceBoundary>
    {confirmCancel && <Modal title="Cancel benchmark run?" onClose={() => setConfirmCancel(false)} busy={busy}>
      <div className="modal-body"><ErrorNotice message={error} /><p className="muted">Cancellation will stop the remaining work for run <strong>{id}</strong>.</p></div>
      <footer className="modal-footer"><Button disabled={busy} onClick={() => setConfirmCancel(false)}>Keep running</Button><Button variant="danger" icon={Ban} busy={busy} onClick={cancel}>Cancel run</Button></footer>
    </Modal>}
  </>;
}
