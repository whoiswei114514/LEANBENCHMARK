import React, { createContext, useContext, useEffect, useRef, useState } from "react";
import {
  Activity, ArrowUpRight, BookOpen, ChevronRight, FileStack, FlaskConical,
  KeyRound, LayoutDashboard, Menu, PanelLeftClose, Settings2, ShieldCheck, Sparkles,
} from "lucide-react";
import { IconButton, Status } from "./components.jsx";
import { api } from "./lib/api.js";
import { FALLBACK_TIERS } from "./lib/format.js";
import { useResource, useRoute } from "./lib/hooks.js";
import Overview from "./pages/Overview.jsx";
import Tasks, { TaskDetail } from "./pages/Tasks.jsx";
import Sources from "./pages/Sources.jsx";
import Runs, { NewRunModal, RunDetail } from "./pages/Runs.jsx";
import Reviews from "./pages/Reviews.jsx";
import Daily from "./pages/Daily.jsx";
import Settings, { AdminAccess } from "./pages/Settings.jsx";

const WorkspaceContext = createContext(null);
export const useWorkspace = () => useContext(WorkspaceContext);

const navigation = [
  { id: "", label: "Overview", icon: LayoutDashboard },
  { id: "tasks", label: "Task library", icon: BookOpen },
  { id: "sources", label: "Sources", icon: FileStack },
  { id: "runs", label: "Benchmark runs", icon: FlaskConical },
  { id: "reviews", label: "Review queue", icon: ShieldCheck },
  { id: "daily", label: "Daily generation", icon: Sparkles },
  { id: "settings", label: "Settings", icon: Settings2 },
];

class ErrorBoundary extends React.Component {
  state = { error: false };
  static getDerivedStateFromError() { return { error: true }; }
  render() {
    if (this.state.error) return (
      <div className="fatal-error"><h1>Workspace unavailable</h1><p>An unexpected interface error occurred.</p>
        <button className="button primary" onClick={() => window.location.reload()}>Reload workspace</button></div>
    );
    return this.props.children;
  }
}

function Console() {
  const route = useRoute();
  const section = route[0] || "";
  const overview = useResource("/api/overview");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [newRun, setNewRun] = useState(null);
  const [adminAccess, setAdminAccess] = useState(false);
  const [compact, setCompact] = useState(() => window.matchMedia("(max-width: 900px)").matches);
  const sidebarRef = useRef(null);
  const validationPending = useRef(false);
  const [corpusValidation, setCorpusValidation] = useState({ busy: false, result: null, error: "" });
  const tiers = overview.data?.tiers?.length ? overview.data.tiers : FALLBACK_TIERS;
  const activeNavigation = navigation.find((item) => item.id === section);

  useEffect(() => {
    setMobileOpen(false);
    document.title = `${activeNavigation?.label || "Workspace"} | LEANBENCHMARK`;
  }, [section, activeNavigation?.label, route[1]]);

  useEffect(() => {
    const query = window.matchMedia("(max-width: 900px)");
    const update = () => { setCompact(query.matches); if (!query.matches) setMobileOpen(false); };
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    if (!mobileOpen) return;
    const previous = document.activeElement;
    const oldOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    sidebarRef.current.querySelector("a").focus();
    const onKey = (event) => {
      if (event.key === "Escape") setMobileOpen(false);
      if (event.key === "Tab") {
        const items = [...sidebarRef.current.querySelectorAll("a, button")];
        if (event.shiftKey && document.activeElement === items[0]) {
          event.preventDefault(); items.at(-1).focus();
        } else if (!event.shiftKey && document.activeElement === items.at(-1)) {
          event.preventDefault(); items[0].focus();
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = oldOverflow;
      if (previous?.isConnected) previous.focus();
    };
  }, [mobileOpen]);

  async function validateCorpus() {
    if (validationPending.current) return;
    validationPending.current = true;
    setCorpusValidation({ busy: true, result: null, error: "" });
    try {
      const result = await api("/api/corpus/validate", { method: "POST" });
      setCorpusValidation({ busy: false, result, error: "" });
      overview.refresh();
    } catch (failure) {
      setCorpusValidation({ busy: false, result: null, error: failure.message });
    } finally {
      validationPending.current = false;
    }
  }

  const content = section === "" ? <Overview />
    : section === "tasks" ? route[1] ? <TaskDetail key={route[1]} id={decodeURIComponent(route[1])} /> : <Tasks />
      : section === "sources" ? <Sources id={route[1] ? decodeURIComponent(route[1]) : null} />
        : section === "runs" ? route[1] ? <RunDetail key={route[1]} id={decodeURIComponent(route[1])} /> : <Runs />
          : section === "reviews" ? <Reviews />
            : section === "daily" ? <Daily />
              : section === "settings" ? <Settings />
                : <div className="empty-state"><h1>Page not found</h1><a href="#/">Return to overview</a></div>;

  return (
    <WorkspaceContext.Provider value={{ overview, tiers, corpusValidation, validateCorpus, openNewRun: (taskIds = []) => setNewRun(taskIds) }}>
      <a className="skip-link" href="#main" onClick={(event) => {
        event.preventDefault(); document.getElementById("main").focus();
      }}>Skip to content</a>
      <div className="app-shell">
        {mobileOpen && <button className="nav-scrim" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
        <aside ref={sidebarRef} id="workspace-navigation" className={`sidebar ${mobileOpen ? "is-open" : ""}`}
          aria-label="Workspace navigation" inert={compact && !mobileOpen}>
          <a className="brand" href="#/" aria-label="LEANBENCHMARK overview">
            <img className="brand-mark" src="/favicon.svg" alt="" width={32} height={32} />
            <span><strong>LEANBENCHMARK</strong><small>FORMAL PROOF EVALUATION</small></span>
          </a>
          <div className="sidebar-caption">WORKSPACE<IconButton className="mobile-nav-close" icon={PanelLeftClose} label="Close navigation" onClick={() => setMobileOpen(false)} /></div>
          <nav>{navigation.map(({ id, label, icon: Icon }, index) => (
            <a key={id} href={`#/${id}`} aria-current={section === id ? "page" : undefined}
              className={`nav-link ${section === id ? "active" : ""} ${index === 5 ? "nav-divider" : ""}`}>
              <Icon size={18} strokeWidth={1.7} aria-hidden="true" /><span>{label}</span>
              {section === id && <ChevronRight size={14} className="nav-chevron" />}
            </a>
          ))}</nav>
          <div className="sidebar-bottom">
            <div className="kernel-line"><Activity size={16} /><span>Lean kernel</span>
              <span className={`connection-dot ${overview.data?.health?.lean ? "connected" : "disconnected"}`} /></div>
            <div className="kernel-caption">{overview.data ? overview.data.health?.lean ? "Available" : "Unavailable" : overview.error ? "Server unreachable" : "Connecting"}</div>
            <div className="sidebar-footer"><span>LEAN 4</span><span>BENCHMARK CONSOLE</span></div>
          </div>
        </aside>
        <div className="main-shell" inert={compact && mobileOpen}>
          <div className="topbar">
            <div className="breadcrumb"><IconButton className="mobile-menu" icon={Menu} label="Open navigation" aria-controls="workspace-navigation" aria-expanded={mobileOpen} onClick={() => setMobileOpen(true)} />
              <span className="breadcrumb-root">Workspace</span><ChevronRight size={13} /><strong>{activeNavigation?.label || "Not found"}</strong></div>
            <div className="topbar-status"><span className="poll-label"><span className="live-dot" />Auto-refresh</span><span className="topbar-divider" /><Status value={overview.error ? "offline" : overview.data ? "online" : "pending"}>{overview.error ? "Disconnected" : overview.data ? "Connected" : "Connecting"}</Status><IconButton icon={KeyRound} label="Administrator access" onClick={() => setAdminAccess(true)} /></div>
          </div>
          <main id="main" tabIndex={-1} className="main-content">{content}</main>
          <footer className="workspace-footer"><span>LEANBENCHMARK</span><span>Lean 4 / Mathlib</span><a href="#/settings">Model configuration<ArrowUpRight size={12} /></a></footer>
        </div>
      </div>
      {newRun !== null && <NewRunModal taskIds={newRun} onClose={() => setNewRun(null)} />}
      {adminAccess && <AdminAccess onClose={() => setAdminAccess(false)} />}
    </WorkspaceContext.Provider>
  );
}

export default function App() {
  return <ErrorBoundary><Console /></ErrorBoundary>;
}
