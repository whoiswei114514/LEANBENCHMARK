import React, { useEffect, useState } from "react";
import { ArrowRight, BookOpen, CheckCheck, FileCheck2, FilePlus2, LoaderCircle, Play, Save, ShieldCheck } from "lucide-react";
import { useWorkspace } from "../App.jsx";
import {
  Button, CodeBlock, Empty, ErrorNotice, Field, GateLegend, Modal, PageHeader,
  RefreshButton, ResourceBoundary, SafeLink, SearchField, SectionHeader, Status, SuccessNotice, TierBadge,
} from "../components.jsx";
import { api, taskQuery } from "../lib/api.js";
import { asList, number } from "../lib/format.js";
import { navigate, useResource } from "../lib/hooks.js";

function ImportTaskModal({ onClose }) {
  const [text, setText] = useState('{\n  "id": "",\n  "tier": "low",\n  "title": "",\n  "statement": "",\n  "formal_statement": "",\n  "reference_proof": ""\n}');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event) {
    event.preventDefault();
    setError("");
    let body;
    try {
      body = JSON.parse(text);
      if (!body || Array.isArray(body) || typeof body !== "object") throw new Error();
    } catch {
      setError("Enter a valid JSON task object.");
      return;
    }
    setBusy(true);
    try {
      const task = await api("/api/tasks/import", { method: "POST", body });
      onClose();
      navigate(`/tasks/${encodeURIComponent(task.id)}`);
    } catch (failure) { setError(failure.message); setBusy(false); }
  }
  return <Modal title="Import task" onClose={onClose} wide busy={busy}>
    <form onSubmit={submit}>
      <div className="modal-body"><ErrorNotice message={error} />
        <Field label="Task JSON"><textarea className="code-input" rows={15} required spellCheck={false}
          value={text} onChange={(event) => setText(event.target.value)} disabled={busy} /></Field>
      </div>
      <footer className="modal-footer"><Button onClick={onClose} disabled={busy}>Cancel</Button>
        <Button type="submit" icon={FilePlus2} variant="primary" busy={busy}>Import candidate</Button></footer>
    </form>
  </Modal>;
}

export default function Tasks() {
  const { tiers, openNewRun, corpusValidation, validateCorpus } = useWorkspace();
  const initialTier = new URLSearchParams(window.location.hash.split("?")[1] || "").get("tier") || "";
  const [tier, setTier] = useState(initialTier);
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState(new Set());
  const [importing, setImporting] = useState(false);
  const resource = useResource(taskQuery(tier, status));
  const tasks = asList(resource.data, "tasks");
  const filtered = tasks.filter((task) => `${task.title} ${task.id} ${task.statement || ""}`.toLowerCase().includes(search.toLowerCase()));
  const selectable = filtered.filter((task) => task.status === "ready");
  const allSelected = selectable.length > 0 && selectable.every((task) => selected.has(task.id));

  useEffect(() => {
    const update = () => setTier(new URLSearchParams(window.location.hash.split("?")[1] || "").get("tier") || "");
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  useEffect(() => {
    if (corpusValidation.result) resource.refresh();
  }, [corpusValidation.result, resource.refresh]);
  useEffect(() => {
    if (!resource.data) return;
    const unavailable = new Set(tasks.filter((task) => task.status !== "ready").map((task) => task.id));
    setSelected((old) => [...old].some((id) => unavailable.has(id))
      ? new Set([...old].filter((id) => !unavailable.has(id))) : old);
  }, [resource.data]);

  function toggle(id) {
    setSelected((old) => {
      const next = new Set(old);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }
  function toggleAll() {
    setSelected((old) => {
      const next = new Set(old);
      selectable.forEach((task) => allSelected ? next.delete(task.id) : next.add(task.id));
      return next;
    });
  }

  return <>
    <PageHeader eyebrow="CORPUS" title="Task library"
      subtitle={`${number(tasks.length)} tasks in the current view`}
      actions={<><RefreshButton resource={resource} /><Button icon={FilePlus2} onClick={() => setImporting(true)}>Import task</Button>
        <Button icon={FileCheck2} busy={corpusValidation.busy} onClick={validateCorpus}>{corpusValidation.busy ? "Validating seeds" : "Validate seeds"}</Button>
        <Button icon={Play} variant="primary" onClick={() => openNewRun([...selected])}>{selected.size ? `Run selected (${selected.size})` : "New run"}</Button></>} />
    <ErrorNotice message={corpusValidation.error} />
    {corpusValidation.busy && <div className="notice neutral" role="status"><LoaderCircle size={17} className="spin" />
      <span>Validating lower-tier references. This may take several minutes.</span></div>}
    {corpusValidation.result && <SuccessNotice message={`${corpusValidation.result.passed} of ${corpusValidation.result.checked} references passed validation.`} />}
    {corpusValidation.result?.results?.some((result) => !result.passed) && <div className="notice warning">
      <span>Failed references: {corpusValidation.result.results.filter((result) => !result.passed).map((result, index) =>
        <React.Fragment key={result.id}>{index > 0 && ", "}<a href={`#/tasks/${encodeURIComponent(result.id)}`}>{result.id}</a></React.Fragment>)}</span>
    </div>}
    <div className="filter-bar">
      <SearchField value={search} onChange={setSearch} label="Search tasks" placeholder="Search tasks or statements" />
      <Field label="Difficulty"><select value={tier} onChange={(event) => setTier(event.target.value)}><option value="">All difficulties</option>{tiers.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}</select></Field>
      <Field label="Readiness"><select value={status} onChange={(event) => setStatus(event.target.value)}><option value="">All tasks</option><option value="ready">Ready</option><option value="candidate">Candidates</option><option value="rejected">Rejected</option></select></Field>
    </div>
    {selected.size > 0 && <div className="selection-bar"><span>{selected.size} ready tasks selected</span><Button onClick={() => setSelected(new Set())}>Clear selection</Button></div>}
    <ResourceBoundary resource={resource} label="Loading tasks">
      {!filtered.length ? <Empty icon={BookOpen} title="No matching tasks" detail={search || tier || status ? "No tasks match the current filters." : "The task library is empty."} />
        : <div className="table-scroll"><table className="data-table task-table">
          <thead><tr><th className="checkbox-cell"><input type="checkbox" aria-label="Select all ready tasks" checked={allSelected}
            ref={(input) => { if (input) input.indeterminate = !allSelected && selectable.some((task) => selected.has(task.id)); }}
            disabled={!selectable.length} onChange={toggleAll} /></th><th>Task</th><th>Difficulty</th><th>Readiness</th><th>Source</th><th><span className="sr-only">Open</span></th></tr></thead>
          <tbody>{filtered.map((task) => <tr key={task.id}>
            <td className="checkbox-cell"><input type="checkbox" aria-label={`Select ${task.title}`} disabled={task.status !== "ready"} checked={selected.has(task.id)} onChange={() => toggle(task.id)} /></td>
            <td><a className="table-primary" href={`#/tasks/${encodeURIComponent(task.id)}`}>{task.title}</a><div className="cell-secondary monospace">{task.id}</div></td>
            <td><TierBadge tier={task.tier} /></td><td><Status value={task.status} />{task.status === "ready" &&
              <div className="cell-secondary">{task.full_eligible ? "Full eligible" : "Smoke only"}</div>}</td>
            <td className="source-cell muted">{task.source?.title || "-"}</td>
            <td><a className="icon-button" aria-label={`Open task ${task.title}`} href={`#/tasks/${encodeURIComponent(task.id)}`}><ArrowRight size={16} /></a></td>
          </tr>)}</tbody>
        </table></div>}
    </ResourceBoundary>
    {importing && <ImportTaskModal onClose={() => setImporting(false)} />}
  </>;
}

export function TaskDetail({ id }) {
  const resource = useResource(`/api/tasks/${encodeURIComponent(id)}`, 0);
  const { openNewRun, overview } = useWorkspace();
  const task = resource.data;
  const [form, setForm] = useState(null);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [editing, setEditing] = useState(false);

  useEffect(() => { setForm(null); setEditing(false); setError(""); setSuccess(""); }, [id]);
  useEffect(() => {
    if (task && !form) setForm({
      formal_statement: task.formal_statement || "",
      reference_proof: task.reference_proof || "",
      imports: (task.imports || ["Mathlib"]).join("\n"),
      reviewer_name: "", notes: "", approve: true, difficulty_confirmed: Boolean(task.full_eligible),
    });
  }, [task, form]);

  async function validate() {
    setBusy("validate"); setError(""); setSuccess("");
    try {
      const checked = await api(`/api/tasks/${encodeURIComponent(id)}/validate`, { method: "POST" });
      resource.setData(checked);
      if (checked.verification?.passed) setSuccess("Reference passed kernel validation.");
      else setError("Reference failed kernel validation. See the validation output.");
      resource.refresh(); overview.refresh();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(""); }
  }
  async function curate(event) {
    event.preventDefault();
    setBusy("curate"); setError(""); setSuccess("");
    try {
      const curated = await api(`/api/tasks/${encodeURIComponent(id)}/curate`, {
        method: "POST", body: {
          formal_statement: form.formal_statement.trim(),
          imports: form.imports.split("\n").map((value) => value.trim()).filter(Boolean),
          ...(form.reference_proof.trim() ? { reference_proof: form.reference_proof.trim() } : {}),
          reviewer_name: form.reviewer_name.trim(), notes: form.notes.trim(), approve: form.approve,
          difficulty_confirmed: form.difficulty_confirmed,
        },
      });
      resource.setData(curated);
      setSuccess("Curation saved. Readiness reflects the server validation.");
      setEditing(false); setForm(null); resource.refresh(); overview.refresh();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(""); }
  }
  const update = (key) => (event) => setForm((old) => ({ ...old, [key]: event.target.value }));

  return <>
    <PageHeader title={task?.title || "Task detail"} back={{ href: "#/tasks", label: "Task library" }}
      subtitle={id} actions={<><RefreshButton resource={resource} /><Button variant="primary" icon={Play} disabled={task?.status !== "ready"} onClick={() => openNewRun([id])}>Run task</Button></>} />
    <ResourceBoundary resource={resource} label="Loading task">
      {task && <>
        <div className="detail-meta"><TierBadge tier={task.tier} /><Status value={task.status} /><GateLegend tier={task.tier} />
          <span className="muted">{task.full_eligible ? "Difficulty calibrated" : "Not calibrated for full runs"}</span></div>
        <ErrorNotice message={error} /><SuccessNotice message={success} />
        {task.readiness_notes && <div className="notice neutral"><ShieldCheck size={18} /><span>{Array.isArray(task.readiness_notes) ? task.readiness_notes.join(" ") : task.readiness_notes}</span></div>}
        <section className="page-section"><SectionHeader title="Mathematical statement" /><div className="prose-text">{task.statement || "No mathematical statement provided."}</div></section>
        <section className="page-section"><SectionHeader title="Source" />
          <dl className="metadata-grid"><div><dt>Title</dt><dd>{task.source?.title || "-"}</dd></div><div><dt>License</dt><dd>{task.source?.license || "Not specified"}</dd></div><div className="span-2"><dt>Reference</dt><dd><SafeLink url={task.source?.url} /></dd></div></dl>
        </section>
        <section className="page-section"><SectionHeader title="Formal target" /><CodeBlock code={task.formal_statement} label="Formal statement" /></section>
        <section className="page-section"><SectionHeader title="Pinned imports" /><CodeBlock code={(task.imports || ["Mathlib"]).join("\n")} label="Pinned imports" /></section>
        {task.reference_proof && <section className="page-section"><details className="reference-disclosure"><summary>Reference proof <span className="private-label">Curator only</span></summary><CodeBlock code={task.reference_proof} label="Reference proof" /></details></section>}
        {task.verification && <section className="page-section">
          <SectionHeader title="Validation result" actions={<Status value={task.verification.passed ? "passed" : "failed"} />} />
          <CodeBlock code={task.verification.output || (task.verification.passed ? "Kernel check passed." : "Kernel check failed.")} label="Validation output" language="Output" />
        </section>}
        <section className="page-section">
          <SectionHeader title="Curation" actions={<div className="inline">
            <Button icon={FileCheck2} busy={busy === "validate"} disabled={Boolean(busy) || !task.reference_proof} onClick={validate}>Validate reference</Button>
            <Button icon={CheckCheck} aria-expanded={editing} disabled={Boolean(busy)} onClick={() => setEditing(!editing)}>{editing ? "Close editor" : "Curate task"}</Button>
          </div>} />
          {editing && form && <form className="curator-form" onSubmit={curate}>
            <Field label="Pinned imports"><textarea className="code-input" rows={3} required value={form.imports} onChange={update("imports")} spellCheck={false} disabled={Boolean(busy)} /></Field>
            <Field label="Formal statement"><textarea className="code-input" rows={9} required maxLength={30000} value={form.formal_statement} onChange={update("formal_statement")} spellCheck={false} disabled={Boolean(busy)} /></Field>
            <Field label="Reference proof" hint={["low", "medium", "high"].includes(task.tier) ? "Required" : "Optional"}>
              <textarea className="code-input" rows={9} maxLength={50000} required={form.approve && ["low", "medium", "high"].includes(task.tier)}
                value={form.reference_proof} onChange={update("reference_proof")} spellCheck={false} disabled={Boolean(busy)} /></Field>
            <div className="form-grid"><Field label="Reviewer name"><input required value={form.reviewer_name} onChange={update("reviewer_name")} maxLength={200} disabled={Boolean(busy)} /></Field>
              <Field label="Readiness decision"><select value={form.approve ? "approve" : "reject"} disabled={Boolean(busy)}
                onChange={(event) => setForm((old) => ({ ...old, approve: event.target.value === "approve" }))}>
                <option value="approve">Approve target</option><option value="reject">Reject target</option></select></Field></div>
            <Field label="Curation notes" hint="10 characters minimum"><textarea rows={3} required minLength={10} maxLength={10000} value={form.notes} onChange={update("notes")} disabled={Boolean(busy)} /></Field>
            <label className="checkbox-label"><input type="checkbox" checked={form.difficulty_confirmed} disabled={Boolean(busy)}
              onChange={(event) => setForm((old) => ({ ...old, difficulty_confirmed: event.target.checked }))} />Difficulty calibrated</label>
            <div className="form-actions"><Button type="submit" variant={form.approve ? "primary" : "danger"} icon={Save} busy={busy === "curate"}
              disabled={Boolean(busy) || !form.formal_statement.trim() || !form.reviewer_name.trim() || form.notes.trim().length < 10}>
              {form.approve ? "Approve curation" : "Record rejection"}</Button></div>
          </form>}
        </section>
      </>}
    </ResourceBoundary>
  </>;
}
