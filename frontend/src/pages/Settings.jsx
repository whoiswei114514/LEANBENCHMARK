import React, { useEffect, useState } from "react";
import { Bot, CalendarClock, KeyRound, PlugZap, Save, ShieldCheck } from "lucide-react";
import { Button, ErrorNotice, Field, Modal, PageHeader, ResourceBoundary, SecretInput, SuccessNotice } from "../components.jsx";
import { useWorkspace } from "../App.jsx";
import { api, hasAdminToken, setAdminToken, settingsPayload } from "../lib/api.js";
import { useResource } from "../lib/hooks.js";

export function AdminAccess({ onClose }) {
  const [token, setToken] = useState("");
  function submit(event) {
    event.preventDefault();
    setAdminToken(token);
    setToken("");
    onClose();
  }
  return <Modal title="Administrator access" onClose={onClose}>
    <form onSubmit={submit}>
      <div className="modal-body">
        <div className="notice neutral"><KeyRound size={17} /><span>{hasAdminToken() ? "Admin token active in this tab." : "No admin token set. Local access is the default."}</span></div>
        <Field label="Administrator token" hint="In-memory only"><input type="password" value={token} onChange={(event) => setToken(event.target.value)} autoComplete="off" spellCheck={false} /></Field>
      </div>
      <footer className="modal-footer">{hasAdminToken() && <Button onClick={() => { setAdminToken(""); onClose(); }}>Clear token</Button>}<Button onClick={onClose}>Cancel</Button><Button type="submit" variant="primary" icon={KeyRound} disabled={!token.trim()}>Apply token</Button></footer>
    </form>
  </Modal>;
}

const emptyConnection = {
  base_url: "", model_id: "", api_key: "", has_key: false,
  transport: "chat_completions", reasoning_effort: "",
};
const reasoningEfforts = ["none", "minimal", "low", "medium", "high", "xhigh", "max"];

export default function Settings() {
  const resource = useResource("/api/settings", 0);
  const { overview } = useWorkspace();
  const [form, setForm] = useState(null);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [tests, setTests] = useState({});
  const [access, setAccess] = useState(false);

  useEffect(() => {
    if (resource.data && !dirty) {
      const connection = (role) => ({
        ...emptyConnection,
        base_url: resource.data[role]?.base_url || "",
        model_id: resource.data[role]?.model_id || "",
        has_key: Boolean(resource.data[role]?.has_key),
        transport: resource.data[role]?.transport ?? "chat_completions",
        reasoning_effort: resource.data[role]?.reasoning_effort ?? "",
      });
      setForm({
        solver: connection("solver"), reviewer: connection("reviewer"),
        daily_enabled: Boolean(resource.data.daily_enabled),
        daily_hour_utc: resource.data.daily_hour_utc ?? 2,
        daily_per_tier: resource.data.daily_per_tier ?? 5,
        arxiv_daily_limit: resource.data.arxiv_daily_limit ?? 20,
      });
    }
  }, [resource.data, dirty]);

  useEffect(() => {
    if (!dirty) return;
    const onBeforeUnload = (event) => { event.preventDefault(); event.returnValue = ""; };
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, [dirty]);

  function update(role, key, value) {
    setForm((old) => ({ ...old, [role]: { ...old[role], [key]: value } }));
    setDirty(true); setSuccess("");
  }
  async function save(event) {
    event.preventDefault(); setBusy("save"); setError(""); setSuccess("");
    try {
      const payload = settingsPayload(form);
      for (const role of ["solver", "reviewer"]) {
        payload[role].transport = form[role].transport;
        payload[role].reasoning_effort = form[role].reasoning_effort || null;
      }
      const saved = await api("/api/settings", { method: "PUT", body: payload });
      setForm({
        ...saved, solver: { ...saved.solver, api_key: "" }, reviewer: { ...saved.reviewer, api_key: "" },
      });
      resource.setData(saved);
      setDirty(false); setSuccess("Settings saved.");
      setTests({}); overview.refresh();
    } catch (failure) { setError(failure.message); }
    finally { setBusy(""); }
  }
  async function test(role) {
    setBusy(role); setTests((old) => ({ ...old, [role]: null }));
    try {
      const result = await api("/api/settings/test", { method: "POST", body: { role } });
      const failed = result?.ok === false || result?.success === false;
      setTests((old) => ({ ...old, [role]: { error: failed, message: result?.detail || result?.message || (failed ? "Connection test failed." : "Saved connection verified.") } }));
    } catch (failure) { setTests((old) => ({ ...old, [role]: { error: true, message: failure.message } })); }
    finally { setBusy(""); }
  }

  return <>
    <PageHeader eyebrow="WORKSPACE" title="Settings" subtitle="Model connections and generation schedule"
      actions={<Button icon={KeyRound} onClick={() => setAccess(true)}>Administrator access</Button>} />
    <ErrorNotice message={error} /><SuccessNotice message={success} />
    <ResourceBoundary resource={resource} label="Loading settings">
      {form && <form onSubmit={save} className="settings-form">
        {["solver", "reviewer"].map((role) => {
          const Icon = role === "solver" ? Bot : ShieldCheck;
          const endpointChanged = form[role].base_url.trim().replace(/\/+$/, "") !==
            (resource.data[role]?.base_url || "").replace(/\/+$/, "");
          return <section className="settings-section" key={role}>
            <div className="settings-section-title"><Icon size={21} /><div><h2>{role === "solver" ? "Solver model" : "Reviewer model"}</h2><p>{role === "solver" ? "Formalization and proof attempts" : "Independent agent verification"}</p></div></div>
            <div className="settings-fields">
              <Field label={`${role === "solver" ? "Solver" : "Reviewer"} base URL`}><input type="url" required value={form[role].base_url} placeholder="https://api.example.com/v1" onChange={(event) => update(role, "base_url", event.target.value)} disabled={Boolean(busy)} autoComplete="url" spellCheck={false} /></Field>
              <div className="form-grid">
                <Field label={`${role === "solver" ? "Solver" : "Reviewer"} model ID`}><input value={form[role].model_id} onChange={(event) => update(role, "model_id", event.target.value)} disabled={Boolean(busy)} autoComplete="off" spellCheck={false} placeholder="model-id" /></Field>
                <Field label={`${role === "solver" ? "Solver" : "Reviewer"} API key`} hint={endpointChanged ? "Endpoint changed" : form[role].has_key ? "Saved" : "Not set"}>
                  <SecretInput label={`${role} API key`} value={form[role].api_key} placeholder={form[role].has_key && !endpointChanged ? "Unchanged" : "API key"} onChange={(event) => update(role, "api_key", event.target.value)} disabled={Boolean(busy)} autoComplete="new-password" spellCheck={false} /></Field>
              </div>
              <div className="form-grid">
                <Field label={`${role === "solver" ? "Solver" : "Reviewer"} transport`}>
                  <select value={form[role].transport} onChange={(event) => update(role, "transport", event.target.value)} disabled={Boolean(busy)}>
                    <option value="chat_completions">Chat Completions</option>
                    <option value="responses">Responses</option>
                  </select>
                </Field>
                <Field label={`${role === "solver" ? "Solver" : "Reviewer"} reasoning effort`}>
                  <select value={form[role].reasoning_effort ?? ""} onChange={(event) => update(role, "reasoning_effort", event.target.value)} disabled={Boolean(busy)}>
                    <option value="">Model default</option>
                    {reasoningEfforts.map((effort) => <option key={effort} value={effort}>{effort}</option>)}
                  </select>
                </Field>
              </div>
              <p className={`connection-note ${endpointChanged && !form[role].api_key.trim() ? "amber-text" : "muted"}`}>
                {endpointChanged ? "New endpoint: the previous key will be cleared unless replaced." : "Blank key preserves the saved key for this endpoint."}</p>
              {tests[role] && (tests[role].error ? <ErrorNotice message={tests[role].message} /> : <SuccessNotice message={tests[role].message} />)}
              <div className="connection-actions"><Button icon={PlugZap} busy={busy === role} disabled={Boolean(busy) || dirty} onClick={() => test(role)}>Test saved {role} connection</Button></div>
            </div>
          </section>;
        })}
        <section className="settings-section">
          <div className="settings-section-title"><CalendarClock size={21} /><div><h2>Daily schedule</h2><p>Automatic corpus updates</p></div></div>
          <div className="settings-fields">
            <label className="switch-field"><span>Enable daily generation</span><input type="checkbox" role="switch" checked={form.daily_enabled}
              disabled={Boolean(busy)} onChange={(event) => { setForm((old) => ({ ...old, daily_enabled: event.target.checked })); setDirty(true); setSuccess(""); }} /><span className="switch-track" aria-hidden="true" /></label>
            <Field label="Generation hour" hint="UTC"><select value={form.daily_hour_utc} disabled={Boolean(busy) || !form.daily_enabled} onChange={(event) => { setForm((old) => ({ ...old, daily_hour_utc: event.target.value })); setDirty(true); setSuccess(""); }}>
              {Array.from({ length: 24 }, (_, hour) => <option key={hour} value={hour}>{String(hour).padStart(2, "0")}:00 UTC</option>)}
            </select></Field>
            <div className="form-grid">
              <Field label="Exercises per tier"><input type="number" required min={1} max={100} step={1} value={form.daily_per_tier} disabled={Boolean(busy)}
                onChange={(event) => { setForm((old) => ({ ...old, daily_per_tier: event.target.value })); setDirty(true); setSuccess(""); }} /></Field>
              <Field label="Daily arXiv limit"><input type="number" required min={1} max={40} step={1} value={form.arxiv_daily_limit} disabled={Boolean(busy)}
                onChange={(event) => { setForm((old) => ({ ...old, arxiv_daily_limit: event.target.value })); setDirty(true); setSuccess(""); }} /></Field>
            </div>
          </div>
        </section>
        <div className="settings-save-bar"><span className="muted">{dirty ? "Unsaved changes" : "All changes saved"}</span><div className="inline">
          <Button disabled={!dirty || Boolean(busy)} onClick={() => { setDirty(false); setError(""); setSuccess(""); }}>Discard changes</Button>
          <Button type="submit" variant="primary" icon={Save} busy={busy === "save"} disabled={!dirty || Boolean(busy)}>Save settings</Button>
        </div></div>
      </form>}
    </ResourceBoundary>
    {access && <AdminAccess onClose={() => setAccess(false)} />}
  </>;
}
