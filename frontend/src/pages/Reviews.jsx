import React, { useState } from "react";
import { CheckCheck, CheckCircle2, ClipboardCheck, RefreshCw, ShieldCheck, XCircle } from "lucide-react";
import { useWorkspace } from "../App.jsx";
import {
  Attempts, Button, CodeBlock, Empty, ErrorNotice, Field, GateVerdicts, Loading, Modal, PageHeader,
  RefreshButton, ResourceBoundary, SafeLink, Status, SuccessNotice, TierBadge,
} from "../components.jsx";
import { api } from "../lib/api.js";
import { asList, number } from "../lib/format.js";
import { useResource } from "../lib/hooks.js";

function ReviewModal({ entry, onClose, onReviewed }) {
  const itemId = entry.item_id || entry.id;
  const taskId = entry.task_id || entry.task?.id;
  const run = useResource(entry.run_id ? `/api/runs/${encodeURIComponent(entry.run_id)}` : null, 0);
  const item = { ...entry, ...(run.data?.items?.find((candidate) => candidate.id === itemId) || {}) };
  const snapshot = item.task_snapshot;
  const [verdict, setVerdict] = useState("approve");
  const [name, setName] = useState("");
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const canReview = Boolean(run.data && snapshot && !run.error &&
    !["queued", "running"].includes(run.data.status) && ["max", "impossible"].includes(item.tier) &&
    item.kernel_passed === true && item.agent_verdict === "approve" && !item.human_verdict);
  const loading = run.loading;

  async function submit(event) {
    event.preventDefault();
    if (!canReview || reason.trim().length < 10) return;
    setBusy(true); setError("");
    try {
      await api(`/api/reviews/${encodeURIComponent(itemId)}`, { method: "POST", body: { verdict, reason: reason.trim(), reviewer_name: name.trim() } });
      onReviewed(verdict); onClose();
    } catch (failure) { setError(failure.message); setBusy(false); }
  }
  return <Modal title="Human review" onClose={onClose} wide busy={busy}>
    <form onSubmit={submit}><div className="modal-body">
      <div className="review-title"><h3>{item.title || entry.task?.title || taskId}</h3><TierBadge tier={item.tier || entry.task?.tier} /></div>
      <div className="cell-secondary monospace">Run {entry.run_id || "-"}</div>
      <GateVerdicts item={item} />
      <ErrorNotice message={run.error} onRetry={run.refresh} />
      {loading ? <Loading label="Loading review evidence" /> : <>
        {snapshot?.statement && <div className="prose-text review-statement">{snapshot.statement}</div>}
        {snapshot?.source?.url && <SafeLink url={snapshot.source.url}>{snapshot.source.title || "Source"}</SafeLink>}
        {snapshot?.formal_statement && <CodeBlock code={snapshot.formal_statement} label="Immutable target" />}
        <Attempts attempts={item.attempts || []} />
        {item.agent_review?.reason && <div className="review-note"><strong>Agent rationale</strong><p>{item.agent_review.reason}</p></div>}
        {item.agent_review?.error && <ErrorNotice message={`Agent review: ${item.agent_review.error}`} />}
        {item.agent_review?.artifact_sha256 && <div className="artifact-digest"><strong>Proof SHA-256</strong><code>{item.agent_review.artifact_sha256}</code></div>}
      </>}
      <section className="review-decision">
        <h3>Decision</h3>
        {!canReview && !loading && <div className="notice warning"><ShieldCheck size={17} /><span>Human decisions require a finished run, an upper-tier kernel pass, agent approval, and immutable task evidence.</span></div>}
        <ErrorNotice message={error} />
        <fieldset className="decision-control" disabled={busy || !canReview}><legend className="sr-only">Human verdict</legend>
          <label className={verdict === "approve" ? "selected" : ""}><input type="radio" name="verdict" value="approve" checked={verdict === "approve"} onChange={() => setVerdict("approve")} /><CheckCircle2 size={17} />Approve</label>
          <label className={verdict === "reject" ? "selected reject" : ""}><input type="radio" name="verdict" value="reject" checked={verdict === "reject"} onChange={() => setVerdict("reject")} /><XCircle size={17} />Reject</label>
        </fieldset>
        <Field label="Reviewer name"><input required autoComplete="name" value={name} onChange={(event) => setName(event.target.value)} disabled={busy || !canReview} maxLength={200} /></Field>
        <Field label="Review reason" hint="10 characters minimum"><textarea required minLength={10} maxLength={10000} rows={4} value={reason} onChange={(event) => setReason(event.target.value)} disabled={busy || !canReview} /></Field>
      </section>
    </div>
      <footer className="modal-footer"><Button onClick={onClose} disabled={busy}>Cancel</Button>
        <Button type="submit" icon={verdict === "approve" ? CheckCheck : XCircle}
          variant={verdict === "approve" ? "primary" : "danger"} busy={busy}
          disabled={loading || !name.trim() || reason.trim().length < 10 || !canReview}>
          {verdict === "approve" ? "Approve proof" : "Reject proof"}
        </Button>
      </footer></form>
  </Modal>;
}

export default function Reviews() {
  const resource = useResource("/api/reviews", 10000);
  const { overview } = useWorkspace();
  const [selected, setSelected] = useState(null);
  const [success, setSuccess] = useState("");
  const [retrying, setRetrying] = useState(null);
  const [retryError, setRetryError] = useState("");
  const entries = asList(resource.data, "reviews");
  async function retryAgent(item) {
    if (retrying || item.status !== "awaiting_agent") return;
    setRetrying(item.id); setRetryError(""); setSuccess("");
    try {
      const result = await api(`/api/reviews/${encodeURIComponent(item.id)}/agent`, { method: "POST" });
      if (result.status === "awaiting_agent") {
        setRetryError(`Agent review is still pending${result.agent_review?.error ? `: ${result.agent_review.error}` : "."}`);
      } else {
        setSuccess("Agent review completed.");
      }
      resource.refresh(); overview.refresh();
    } catch (failure) { setRetryError(failure.message); }
    finally { setRetrying(null); }
  }
  return <>
    <PageHeader eyebrow="VERIFICATION" title="Review queue" subtitle={`${number(entries.filter((entry) => entry.status === "awaiting_human").length)} awaiting human review / ${number(entries.filter((entry) => entry.status === "awaiting_agent").length)} awaiting agent review`}
      actions={<RefreshButton resource={resource} />} />
    <SuccessNotice message={success} />
    <ErrorNotice message={retryError} />
    <ResourceBoundary resource={resource} label="Loading review queue">
      {!entries.length ? <Empty icon={ClipboardCheck} title="Review queue clear" detail="No proofs are awaiting human review." />
        : <div className="table-scroll"><table className="data-table">
          <thead><tr><th>Proof / run</th><th>Difficulty</th><th>Kernel</th><th>Agent</th><th><span className="sr-only">Review</span></th></tr></thead>
          <tbody>{entries.map((item) => <tr key={item.item_id || item.id}>
            <td><strong className="table-primary">{item.title || item.task?.title || item.task_id}</strong><a className="cell-secondary monospace" href={`#/runs/${encodeURIComponent(item.run_id)}`}>{item.run_id}</a></td>
            <td><TierBadge tier={item.tier || item.task?.tier} /></td>
            <td><Status value={item.kernel_passed === true ? "passed" : item.kernel_passed === false ? "failed" : "pending"} /></td>
            <td><Status value={item.agent_verdict} /></td>
            <td><div className="inline">
              {item.status === "awaiting_agent" && <Button icon={RefreshCw} busy={retrying === item.id}
                disabled={Boolean(retrying)} onClick={() => retryAgent(item)}>Retry agent</Button>}
              <Button icon={ShieldCheck} disabled={retrying === item.id} onClick={() => setSelected(item)}>
                {item.status === "awaiting_agent" ? "Inspect proof" : "Review proof"}</Button>
            </div></td>
          </tr>)}</tbody>
        </table></div>}
    </ResourceBoundary>
    {selected && <ReviewModal entry={selected} onClose={() => setSelected(null)} onReviewed={(verdict) => {
      setSuccess(verdict === "approve" ? "Human approval recorded." : "Human rejection recorded.");
      resource.refresh(); overview.refresh();
    }} />}
  </>;
}
