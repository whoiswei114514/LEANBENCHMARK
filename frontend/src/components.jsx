import React, { useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import {
  AlertCircle, ArrowLeft, ArrowRight, Check, CheckCircle2, ChevronDown,
  ChevronRight, Copy, ExternalLink, Eye, EyeOff, FileCode2, LoaderCircle, RefreshCw,
  Search, ShieldCheck, X,
} from "lucide-react";
import { date, label, number, safeUrl, tierGates, verdictValue } from "./lib/format.js";

export function IconButton({ icon: Icon, label: text, className = "", ...props }) {
  return (
    <button type="button" className={`icon-button ${className}`} aria-label={text} title={text} {...props}>
      <Icon size={17} aria-hidden="true" />
    </button>
  );
}

export function Button({ icon: Icon, children, busy, className = "", variant = "secondary", ...props }) {
  return (
    <button type="button" className={`button ${variant} ${className}`} aria-busy={Boolean(busy)}
      {...props} disabled={props.disabled || busy}>
      {busy ? <LoaderCircle className="spin" size={16} aria-hidden="true" /> : Icon && <Icon size={16} aria-hidden="true" />}
      {children}
    </button>
  );
}

export function SecretInput({ id, label: text, ...props }) {
  const [visible, setVisible] = useState(false);
  return <div className="secret-input">
    <input id={id} type={visible ? "text" : "password"} {...props} />
    <IconButton icon={visible ? EyeOff : Eye} label={`${visible ? "Hide" : "Show"} ${text}`}
      aria-pressed={visible} onClick={() => setVisible(!visible)} disabled={props.disabled} />
  </div>;
}

export function Status({ value, children }) {
  const normalized = String(verdictValue(value)).toLowerCase();
  const tone = ["ready", "passed", "pass", "completed", "approve", "approved", "accepted", "online", "succeeded"].includes(normalized)
    ? "green"
    : ["failed", "error", "reject", "rejected", "offline", "cancelled", "canceled", "interrupted"].includes(normalized)
      ? "red"
      : ["running", "pending", "queued", "pending_review", "awaiting_review", "candidate", "awaiting_human", "awaiting_agent", "completed_with_errors"].includes(normalized)
        ? "amber"
        : "neutral";
  return <span className={`status ${tone}`}><span className="status-dot" />{children || label(normalized)}</span>;
}

export function TierBadge({ tier }) {
  return <span className={`tier-badge tier-${String(tier).toLowerCase()}`}>{label(tier)}</span>;
}

export function PageHeader({ eyebrow, title, subtitle, actions, back }) {
  return (
    <header className="page-header">
      <div className="page-heading">
        {back && <a className="back-link" href={back.href}><ArrowLeft size={14} />{back.label}</a>}
        {eyebrow && <div className="eyebrow">{eyebrow}</div>}
        <h1>{title}</h1>
        {subtitle && <p className="page-subtitle">{subtitle}</p>}
      </div>
      {actions && <div className="header-actions">{actions}</div>}
    </header>
  );
}

export function RefreshButton({ resource }) {
  return <IconButton label="Refresh" icon={RefreshCw} className={resource.refreshing ? "refreshing" : ""}
    disabled={resource.loading || resource.refreshing} onClick={resource.refresh} />;
}

export function ErrorNotice({ message, onRetry }) {
  if (!message) return null;
  return (
    <div role="alert" className="notice error">
      <AlertCircle size={17} aria-hidden="true" />
      <span>{message}</span>
      {onRetry && <Button icon={RefreshCw} onClick={onRetry}>Retry</Button>}
    </div>
  );
}

export function SuccessNotice({ message }) {
  if (!message) return null;
  return <div role="status" className="notice success"><CheckCircle2 size={17} />{message}</div>;
}

export function Loading({ label: text = "Loading workspace" }) {
  return <div role="status" className="loading"><LoaderCircle size={21} className="spin" /><span>{text}</span></div>;
}

export function Empty({ icon: Icon = FileCode2, title, detail, action }) {
  return (
    <div className="empty-state">
      <Icon size={28} strokeWidth={1.4} aria-hidden="true" />
      <h3>{title}</h3>
      {detail && <p>{detail}</p>}
      {action}
    </div>
  );
}

export function ResourceBoundary({ resource, children, label: text }) {
  return <>
    <ErrorNotice message={resource.error} onRetry={resource.refresh} />
    {resource.loading ? <Loading label={text} /> : resource.data !== null ? children : null}
  </>;
}

export function SectionHeader({ title, count, actions }) {
  return <div className="section-header"><h2>{title}{count !== undefined && <span className="count">{number(count)}</span>}</h2>{actions}</div>;
}

export function SearchField({ value, onChange, label: text = "Search", placeholder = "Search" }) {
  const id = useId();
  return (
    <div className="search-field">
      <Search size={16} aria-hidden="true" />
      <label className="sr-only" htmlFor={id}>{text}</label>
      <input id={id} type="search" value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} />
    </div>
  );
}

export function Field({ label: text, hint, children, className = "" }) {
  const id = useId();
  const control = React.Children.only(children);
  return (
    <div className={`field ${className}`}>
      <div className="field-label"><label htmlFor={id}>{text}</label>{hint && <span id={`${id}-hint`} className="field-hint">{hint}</span>}</div>
      {React.cloneElement(control, { id, ...(hint ? { "aria-describedby": `${id}-hint` } : {}) })}
    </div>
  );
}

export function Modal({ title, children, onClose, wide = false, busy = false }) {
  const titleId = useId();
  const dialogRef = useRef(null);
  const closeRef = useRef(onClose);
  const busyRef = useRef(busy);
  closeRef.current = onClose;
  busyRef.current = busy;

  useEffect(() => {
    const previous = document.activeElement;
    const oldOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const dialog = dialogRef.current;
    const focusable = () => Array.from(dialog.querySelectorAll(
      'button:not([disabled]), a[href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex="0"]',
    ));
    dialog.focus({ preventScroll: true });
    const onKeyDown = (event) => {
      if (event.key === "Escape" && !busyRef.current) closeRef.current();
      if (event.key === "Tab") {
        const items = focusable();
        const first = items[0];
        const last = items[items.length - 1];
        if (!first) { event.preventDefault(); dialog.focus(); }
        else if (event.shiftKey && (document.activeElement === first || document.activeElement === dialog)) {
          event.preventDefault(); last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault(); first.focus();
        }
      }
    };
    dialog.addEventListener("keydown", onKeyDown);
    return () => {
      dialog.removeEventListener("keydown", onKeyDown);
      document.body.style.overflow = oldOverflow;
      if (previous?.isConnected) previous.focus();
    };
  }, []);

  return createPortal(
    <div className="modal-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget && !busy) onClose();
    }}>
      <section ref={dialogRef} role="dialog" aria-modal="true" aria-labelledby={titleId}
        tabIndex={-1} className={`modal ${wide ? "modal-wide" : ""}`}>
        <header className="modal-header"><h2 id={titleId}>{title}</h2><IconButton icon={X} label="Close dialog" onClick={onClose} disabled={busy} /></header>
        {children}
      </section>
    </div>,
    document.body,
  );
}

export function SafeLink({ url, children }) {
  const href = safeUrl(url);
  return href
    ? <a className="external-link" href={href} target="_blank" rel="noopener noreferrer">{children || href}<ExternalLink size={13} aria-hidden="true" /></a>
    : <span>{children || url || "-"}</span>;
}

export function CodeBlock({ code, language = "Lean", label: text }) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState("");
  const timer = useRef(null);
  useEffect(() => () => clearTimeout(timer.current), []);
  async function copy() {
    try {
      await navigator.clipboard.writeText(String(code));
      setCopied(true);
      setCopyError("");
      clearTimeout(timer.current);
      timer.current = setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopyError("Clipboard unavailable.");
    }
  }
  return (
    <div className="code-block">
      <div className="code-heading"><span>{text || language}</span><div className="inline">{copyError && <span role="status">{copyError}</span>}
        <IconButton icon={copied ? Check : Copy} label={copied ? "Copied" : `Copy ${text || language}`} onClick={copy} /></div></div>
      <pre tabIndex={0} aria-label={text || `${language} code`}><code>{code || "No content available."}</code></pre>
    </div>
  );
}

export function GateVerdicts({ item }) {
  const gates = tierGates(item.tier);
  return (
    <div className="gate-verdicts">
      <div><span>Kernel</span><Status value={item.kernel_passed === true ? "passed" : item.kernel_passed === false && item.attempts?.length ? "failed" : "pending"} /></div>
      <div><span>Agent</span>{gates.agent ? <Status value={item.agent_verdict} /> : <span className="not-required">Not required</span>}</div>
      <div><span>Human</span>{gates.human ? <Status value={item.human_verdict} /> : <span className="not-required">Not required</span>}</div>
    </div>
  );
}

export function Attempts({ attempts = [] }) {
  const [active, setActive] = useState(null);
  const [tab, setTab] = useState("code");
  if (!attempts.length) return <Empty title="No attempts yet" detail="Proof attempts are pending." />;
  const selected = attempts.find((attempt, index) => (attempt.index ?? index + 1) === active) || attempts[attempts.length - 1];
  return (
    <div className="attempts">
      <div className="attempt-toolbar">
        <Field label="Attempt">
          <select value={selected.index ?? attempts.indexOf(selected) + 1} onChange={(event) => setActive(Number(event.target.value))}>
            {attempts.map((attempt, index) => <option key={attempt.index ?? index} value={attempt.index ?? index + 1}>
              {`Attempt ${attempt.index ?? index + 1} / ${attempt.passed ? "passed" : "not passed"}`}
            </option>)}
          </select>
        </Field>
        <div className="tabs" role="group" aria-label="Attempt content">
          <button type="button" aria-pressed={tab === "code"} onClick={() => setTab("code")}>Proof code</button>
          <button type="button" aria-pressed={tab === "output"} onClick={() => setTab("output")}>Kernel output</button>
        </div>
      </div>
      <CodeBlock code={tab === "code" ? selected.code : selected.output}
        language={tab === "code" ? "Lean" : "Output"} label={tab === "code" ? "Proof code" : "Kernel output"} />
    </div>
  );
}

export function RunTable({ runs, compact = false }) {
  if (!runs.length) return <Empty title="No benchmark runs" detail="No runs have been recorded." />;
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead><tr><th>Run</th><th>Status</th><th>Score</th>{!compact && <th>Mode</th>}<th>Created</th><th><span className="sr-only">Open</span></th></tr></thead>
        <tbody>{runs.map((run) => <tr key={run.id}>
          <td><a className="table-primary monospace run-id" href={`#/runs/${encodeURIComponent(run.id)}`} title={run.id}>{run.id}</a><div className="cell-secondary">{run.model || "Unspecified model"}{compact && ` / ${label(run.mode)}`}</div></td>
          <td><Status value={run.status} /></td>
          <td className="numeric"><strong>{number(run.score)}</strong><span className="muted"> / {number(run.max_score)}</span></td>
          {!compact && <td>{label(run.mode)}{(run.comparable === false || run.mode === "smoke") && <div className="cell-secondary amber-text">Noncomparable</div>}</td>}
          <td className="muted nowrap">{date(run.created_at)}</td>
          <td><a className="icon-button" aria-label={`Open run ${run.id}`} href={`#/runs/${encodeURIComponent(run.id)}`}><ArrowRight size={16} /></a></td>
        </tr>)}</tbody>
      </table>
    </div>
  );
}

export function ExpandButton({ expanded, onClick, label: text }) {
  return <IconButton icon={expanded ? ChevronDown : ChevronRight} label={text}
    aria-expanded={expanded} onClick={onClick} />;
}

export function GateLegend({ tier }) {
  const gates = tierGates(tier);
  return <span className="gate-label"><ShieldCheck size={14} />Kernel{gates.agent && " + agent"}{gates.human && " + human"}</span>;
}
