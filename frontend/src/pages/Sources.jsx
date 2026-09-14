import React, { useRef, useState } from "react";
import { ArrowRight, FilePlus2, FileStack, FileText, Plus, Sparkles, Upload } from "lucide-react";
import { useWorkspace } from "../App.jsx";
import {
  Button, Empty, ErrorNotice, Field, Modal, PageHeader, RefreshButton, ResourceBoundary,
  SafeLink, SearchField, SectionHeader, SuccessNotice,
} from "../components.jsx";
import { api } from "../lib/api.js";
import { asList, bytes, date, number } from "../lib/format.js";
import { useResource } from "../lib/hooks.js";

function UploadModal({ onClose, onUploaded }) {
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState("");
  const [license, setLicense] = useState("user-provided; redistribution not authorized");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef(null);
  function chooseFile(value) {
    if (value && value.size > 20 * 1024 * 1024) {
      setError("Upload exceeds the 20 MiB limit."); setFile(null); return;
    }
    if (value && !/\.(pdf|txt|md|tex|json|csv|zip)$/i.test(value.name)) {
      setError("Supported sources: PDF, TXT, Markdown, TeX, JSON, CSV, ZIP collection."); setFile(null); return;
    }
    setError(""); setFile(value);
  }
  async function submit(event) {
    event.preventDefault();
    if (!file || busy) return;
    setBusy(true); setError("");
    const body = new FormData();
    body.append("file", file);
    body.append("license", license.trim());
    if (title.trim()) body.append("title", title.trim());
    try {
      await api("/api/sources", { method: "POST", body });
      onUploaded(file.name); onClose();
    } catch (failure) { setError(failure.message); setBusy(false); }
  }
  return <Modal title="Upload source" onClose={onClose} busy={busy}>
    <form onSubmit={submit}>
      <div className="modal-body">
        <ErrorNotice message={error} />
        <div className={`upload-zone ${dragging ? "dragging" : ""}`}
          onDragOver={(event) => { event.preventDefault(); if (!busy) setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => { event.preventDefault(); setDragging(false); if (!busy) chooseFile(event.dataTransfer.files?.[0] || null); }}>
          {file ? <FileText size={29} /> : <Upload size={29} />}
          <strong>{file ? file.name : "Source document"}</strong>
          <span>{file ? bytes(file.size) : "PDF, TXT, MD, TeX, JSON, CSV, ZIP / 20 MiB"}</span>
          <Button icon={FilePlus2} disabled={busy} onClick={() => inputRef.current.click()}>{file ? "Change file" : "Choose file"}</Button>
          <input className="sr-only" ref={inputRef} type="file" accept=".pdf,.txt,.md,.tex,.json,.csv,.zip" aria-label="Source file" disabled={busy} onChange={(event) => chooseFile(event.target.files?.[0] || null)} />
        </div>
        <Field label="Source title" hint="Optional"><input value={title} onChange={(event) => setTitle(event.target.value)} placeholder={file?.name || "Untitled source"} disabled={busy} /></Field>
        <Field label="License"><input required value={license} onChange={(event) => setLicense(event.target.value)} disabled={busy} /></Field>
      </div>
      <footer className="modal-footer"><Button onClick={onClose} disabled={busy}>Cancel</Button><Button type="submit" variant="primary" icon={Upload} busy={busy} disabled={!file}>Upload source</Button></footer>
    </form>
  </Modal>;
}

function ExtractModal({ source, onClose, onQueued }) {
  const { tiers } = useWorkspace();
  const [tier, setTier] = useState(tiers[0]?.id || "low");
  const [count, setCount] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      await api(`/api/sources/${encodeURIComponent(source.id)}/extract`, { method: "POST", body: { tier, count: Number(count) } });
      onQueued(); onClose();
    } catch (failure) { setError(failure.message); setBusy(false); }
  }
  return <Modal title="Extract tasks" onClose={onClose} busy={busy}>
    <form onSubmit={submit}><div className="modal-body">
      <div className="source-summary"><FileText size={19} /><strong>{source.title || source.filename || source.id}</strong></div>
      <ErrorNotice message={error} />
      <div className="form-grid">
        <Field label="Difficulty"><select value={tier} onChange={(event) => setTier(event.target.value)} disabled={busy}>{tiers.filter((item) => ["low", "medium", "high", "xhigh"].includes(item.id)).map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}</select></Field>
        <Field label="Task count"><input required type="number" min={1} max={20} step={1} value={count} onChange={(event) => setCount(event.target.value)} disabled={busy} /></Field>
      </div>
    </div><footer className="modal-footer"><Button onClick={onClose} disabled={busy}>Cancel</Button><Button type="submit" variant="primary" icon={Sparkles} busy={busy}>Queue extraction</Button></footer></form>
  </Modal>;
}

export default function Sources({ id }) {
  const resource = useResource("/api/sources");
  const detail = useResource(id ? `/api/sources/${encodeURIComponent(id)}` : null, 0);
  const { overview } = useWorkspace();
  const [search, setSearch] = useState("");
  const [upload, setUpload] = useState(false);
  const [extract, setExtract] = useState(null);
  const [success, setSuccess] = useState("");
  const sources = asList(resource.data, "sources");
  const source = id ? detail.data : null;
  const filtered = sources.filter((entry) => `${entry.title || ""} ${entry.filename || ""} ${entry.id}`.toLowerCase().includes(search.toLowerCase()));

  return <>
    <PageHeader eyebrow={id ? undefined : "CORPUS"} title={id ? source?.title || "Source detail" : "Sources"}
      back={id ? { href: "#/sources", label: "Sources" } : undefined}
      subtitle={id ? source?.filename || source?.id : `${number(sources.length)} source documents`}
      actions={<><RefreshButton resource={id ? detail : resource} />{source && <Button icon={Sparkles} onClick={() => setExtract(source)}>Extract tasks</Button>}<Button variant="primary" icon={Plus} onClick={() => setUpload(true)}>Upload source</Button></>} />
    <SuccessNotice message={success} />
    {!id && <div className="filter-bar"><SearchField label="Search sources" value={search} onChange={setSearch} placeholder="Search sources" /></div>}
    <ResourceBoundary resource={id ? detail : resource} label={id ? "Loading source text" : "Loading sources"}>
      {id ? source ? <>
        <dl className="metadata-grid source-metadata">
          <div><dt>Filename</dt><dd>{source.filename || "-"}</dd></div>
          <div><dt>Uploaded</dt><dd>{date(source.uploaded_at || source.created_at)}</dd></div>
          <div><dt>Text length</dt><dd>{number(source.text_length)} characters</dd></div>
          <div><dt>License</dt><dd>{source.license || "Not specified"}</dd></div>
          {source.url && <div className="span-2"><dt>Reference</dt><dd><SafeLink url={source.url} /></dd></div>}
        </dl>
        <section className="page-section"><SectionHeader title="Extracted text" /><div className="source-text prose-text">{source.text || source.extracted_text || "No extracted text returned by the server."}</div></section>
      </> : <Empty title="Source not found" detail="This source is not available in the current collection." action={<a className="button secondary" href="#/sources">All sources</a>} />
        : !filtered.length ? <Empty icon={FileStack} title={search ? "No matching sources" : "No sources yet"}
          detail={search ? "No documents match the current search." : "The source collection is empty."}
          action={!search && <Button icon={Upload} onClick={() => setUpload(true)}>Upload source</Button>} />
          : <div className="table-scroll"><table className="data-table">
            <thead><tr><th>Document</th><th>Text length</th><th>License</th><th>Uploaded</th><th><span className="sr-only">Actions</span></th></tr></thead>
            <tbody>{filtered.map((entry) => <tr key={entry.id}>
              <td><div className="document-name"><span className="file-glyph"><FileText size={19} /></span><div><a className="table-primary" href={`#/sources/${encodeURIComponent(entry.id)}`}>{entry.title || entry.filename || entry.id}</a><div className="cell-secondary">{entry.filename || entry.id}</div></div></div></td>
              <td className="numeric">{number(entry.text_length)}</td><td className="muted">{entry.license || "Not specified"}</td><td className="muted nowrap">{date(entry.uploaded_at || entry.created_at)}</td>
              <td><div className="inline"><Button icon={Sparkles} onClick={() => setExtract(entry)}>Extract</Button><a className="icon-button" href={`#/sources/${encodeURIComponent(entry.id)}`} aria-label={`Open source ${entry.title || entry.id}`}><ArrowRight size={16} /></a></div></td>
            </tr>)}</tbody>
          </table></div>}
    </ResourceBoundary>
    {upload && <UploadModal onClose={() => setUpload(false)} onUploaded={(name) => { setSuccess(`${name} uploaded.`); resource.refresh(); overview.refresh(); }} />}
    {extract && <ExtractModal source={extract} onClose={() => setExtract(null)} onQueued={() => { setSuccess("Task extraction queued."); resource.refresh(); overview.refresh(); }} />}
  </>;
}
