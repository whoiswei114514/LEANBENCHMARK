import React from "react";
import { ArrowRight, ArrowUpRight, BookOpen, CheckCircle2, CircleDashed, Play, ShieldCheck, Sparkles } from "lucide-react";
import { useWorkspace } from "../App.jsx";
import { Button, GateLegend, PageHeader, RefreshButton, ResourceBoundary, RunTable, SectionHeader, TierBadge } from "../components.jsx";
import { number } from "../lib/format.js";

export default function Overview() {
  const { overview, openNewRun } = useWorkspace();
  const data = overview.data;
  const tiers = data?.tiers || [];
  const ready = tiers.reduce((sum, tier) => sum + (Number(tier.ready) || 0), 0);
  const candidates = tiers.reduce((sum, tier) => sum + (Number(tier.candidates) || 0), 0);
  const fullReady = tiers.reduce((sum, tier) => sum + (Number(tier.full_ready) || 0), 0);
  const covered = tiers.filter((tier) => (Number(tier.full_ready) || 0) >= tier.quota).length;
  return (
    <>
      <PageHeader eyebrow="LEANBENCHMARK / EVALUATION WORKSPACE" title="Benchmark overview"
        subtitle="Stratified evaluation / library-assisted Lean 4 proofs"
        actions={<><RefreshButton resource={overview} /><Button variant="primary" icon={Play} onClick={() => openNewRun()}>New run</Button></>} />
      <ResourceBoundary resource={overview} label="Loading benchmark overview">
        <div className="stats-band">
          <div className="stat"><div className="stat-label"><CheckCircle2 size={16} />Full-benchmark ready</div><div className="stat-value">{number(fullReady)}<span>/ {number(data?.full_count)}</span></div><div className="stat-foot">{number(ready)} executable / {covered} of {tiers.length} quotas available</div></div>
          <div className="stat"><div className="stat-label"><CircleDashed size={16} />Candidates</div><div className="stat-value">{number(candidates)}</div><div className="stat-foot">Awaiting curation or validation</div></div>
          <div className="stat"><div className="stat-label"><ShieldCheck size={16} />Maximum score</div><div className="stat-value">{number(data?.max_score)}<span>points</span></div><div className="stat-foot">{number(data?.full_count)} tasks in a full benchmark</div></div>
        </div>
        <section className="page-section">
          <SectionHeader title="Difficulty distribution" actions={<a className="text-link" href="#/tasks">Task library<ArrowUpRight size={15} /></a>} />
          <div className="table-scroll">
            <table className="data-table tier-table">
              <thead><tr><th>Difficulty / directory</th><th>Full ready / quota</th><th>Executable</th><th>Candidates</th><th>Points / task</th><th>Verification</th><th><span className="sr-only">Open</span></th></tr></thead>
              <tbody>{tiers.map((tier) => <tr key={tier.id}>
                <td><TierBadge tier={tier.id} /><div className="cell-secondary monospace">Title/{tier.directory.replace(/^\/Title\//, "")}</div></td>
                <td><div className="quota-heading"><strong>{number(tier.full_ready ?? 0)}</strong><span>/ {number(tier.quota)}</span></div>
                  <div className={`quota-track ${(tier.full_ready || 0) >= tier.quota ? "is-complete" : ""}`} role="meter"
                    aria-label={`${tier.label} quota`} aria-valuemin={0} aria-valuemax={tier.quota}
                    aria-valuenow={Math.min(Number(tier.full_ready) || 0, tier.quota)}>
                    <div style={{ width: `${Math.min(100, ((Number(tier.full_ready) || 0) / tier.quota) * 100)}%` }} />
                  </div></td>
                <td className="numeric muted">{number(tier.ready)}</td>
                <td className="numeric muted">{number(tier.candidates)}</td><td className="numeric">{number(tier.points)}<span className="muted"> pts</span></td>
                <td><GateLegend tier={tier.id} /></td>
                <td><a className="icon-button" aria-label={`Browse ${tier.label} tasks`} href={`#/tasks?tier=${encodeURIComponent(tier.id)}`}><ArrowRight size={16} /></a></td>
              </tr>)}</tbody>
            </table>
          </div>
          <div className="section-footnote"><span className={`status-dot ${covered === tiers.length ? "green-dot" : "amber-dot"}`} />
            {covered === tiers.length ? "All calibrated tier quotas are available." : "Full runs require calibrated tasks in every tier. Smoke-only seeds are excluded."}
          </div>
        </section>
        <section className="page-section">
          <SectionHeader title="Recent runs" count={data?.recent_runs?.length || 0} actions={<a className="text-link" href="#/runs">All runs<ArrowRight size={15} /></a>} />
          <RunTable runs={data?.recent_runs || []} compact />
        </section>
        <div className="overview-links">
          <a href="#/sources"><BookOpen size={20} /><span><strong>Source collection</strong><small>Papers, reference material, and answer keys</small></span><ArrowUpRight size={16} /></a>
          <a href="#/daily"><Sparkles size={20} /><span><strong>Daily generation</strong><small>Generated exercises and arXiv candidates</small></span><ArrowUpRight size={16} /></a>
        </div>
      </ResourceBoundary>
    </>
  );
}
