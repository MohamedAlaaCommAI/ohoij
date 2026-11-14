// ============================================================
// Pages 7-10: Portfolio, Scientific Comparison, Provenance, About
// ============================================================
import { useMemo, useState } from "react";
import { useApi } from "../services/adapterContext";
import { useAsync } from "../hooks/useAsync";
import { SourceBanner, Loading, ErrorBox, EmptyState, SectionTitle, Stat } from "../components/ui";
import { RadarChart, SiteMap } from "../charts/svg";
import { bodyLabel, fmtCoord, Missing, siteById, useNav } from "../app/state";

export function PortfolioPage() {
  const { adapter } = useApi();
  const { targetId, go } = useNav();
  const sitesQ = useAsync(() => adapter.listSites(), [adapter]);
  const rankQ = useAsync(() => (targetId ? adapter.getTargetRanking(targetId) : Promise.resolve(null)), [adapter, targetId]);
  const portQ = useAsync(() => (targetId ? adapter.getPortfolio(targetId) : Promise.resolve([])), [adapter, targetId]);

  if (!targetId) return (
    <div className="page container fade-in">
      <EmptyState title="Pick a target first" hint="The analog portfolio is defined per planetary target." />
      <button className="btn primary" onClick={() => go("explorer")} style={{ marginTop: 14 }}>Go to Explorer</button>
    </div>
  );
  if (portQ.loading) return <div className="page container"><Loading label="Deriving portfolio…" /></div>;

  const target = siteById(sitesQ.data ?? [], targetId);
  const members = portQ.data ?? [];

  return (
    <div className="page fade-in container">
      <SourceBanner />
      <div className="eyebrow">Stage 7 — analog portfolio</div>
      <h1>Complementary analog portfolio for {targetId}</h1>
      <p style={{ maxWidth: 720 }}>
        A ranking answers "which single site is most similar?". A <b>portfolio</b> answers a
        different question: which <i>set</i> of sites jointly covers the widest evidence space for
        testing hardware and operations? Members are chosen for complementarity across the five
        evidence channels — explicitly distinct from the ranking order.
      </p>
      {target && (
        <div className="notice" style={{ margin: "14px 0" }}>
          Portfolio derivation for <b>{target.id}</b>: members 1-2 anchor terrain evidence; member 3
          adds the gated mineral/ordinal proxy dimension; member 4 is selected from the
          strong-analog AND favorable-suitability quadrant. Redundancy is computed from measured
          channel shares of squared distance.
        </div>
      )}

      <div className="grid cols-2 section">
        {members.length === 0 && <EmptyState title="Portfolio unavailable in the current adapter" />}
        {members.map((m, i) => {
          const s = siteById(sitesQ.data ?? [], m.id);
          return (
            <div className="card" key={m.id}>
              <div className="card-title">
                <h3 style={{ margin: 0 }}>Member {i + 1} · {m.id}</h3>
                <span className="badge gold">ROLE {i + 1}</span>
              </div>
              <div style={{ color: "var(--text-1)", margin: "4px 0" }}>{s?.name ?? ""}</div>
              <div className="kv" style={{ marginTop: 8 }}>
                <span className="k">ROLE</span><span className="v small">{m.role}</span>
                <span className="k">CONTRIBUTION</span><span className="v small">{m.contribution}</span>
                <span className="k">REDUNDANCY</span><span className="v small">{m.redundancy}</span>
                {s && <><span className="k">COORD</span><span className="v mono">{fmtCoord(s.lat, s.lon)}</span></>}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ------------------------------------------------------------------
export function ComparisonPage() {
  const { adapter } = useApi();
  const { targetId, compareList, toggleCompare, go } = useNav();
  const sitesQ = useAsync(() => adapter.listSites(), [adapter]);
  const rankQ = useAsync(() => (targetId ? adapter.getTargetRanking(targetId) : Promise.resolve(null)), [adapter, targetId]);
  const [multiTargets, setMultiTargets] = useState<string[]>([]);

  const allTargets = useMemo(() => (sitesQ.data ?? []).filter((s) => s.body !== "earth"), [sitesQ.data]);
  const selected = compareList.length ? compareList : (rankQ.data?.analogs.slice(0, 4).map((a) => a.id) ?? []);
  const featsQ = useAsync(() => Promise.all(selected.map((id) => adapter.getFeatures(id).then((f) => [id, f] as const))), [adapter, selected.join(",")]);

  if (sitesQ.loading) return <div className="page container"><Loading /></div>;

  return (
    <div className="page fade-in container">
      <SourceBanner />
      <div className="eyebrow">Stage 8 — scientific comparison</div>
      <h1>Side-by-side scientific comparison</h1>
      <p className="small muted" style={{ maxWidth: 700 }}>
        Compare one planetary target with multiple Earth analogs, multiple Earth sites, or switch
        the reference target below. Missing cells render as MISSING — never as zeros.
      </p>

      <SectionTitle eyebrow="reference target" title="Target under comparison">
        <div className="row">
          <select value={targetId ?? ""} onChange={(e) => { const v = e.target.value; if (v) { go("profile"); window.dispatchEvent(new CustomEvent("analogatlas:target", { detail: v })); } }}>
            {allTargets.slice(0, 40).map((t) => <option key={t.id} value={t.id}>{t.id} — {t.name}</option>)}
          </select>
          <span className="small muted">changes propagate to Ranking / Fidelity / Portfolio</span>
        </div>
      </SectionTitle>

      <SectionTitle eyebrow="candidates" title={`Comparison set (${selected.length})`}>
        <div className="row" style={{ marginBottom: 10 }}>
          {(rankQ.data?.analogs.slice(0, 8).map((a) => a.id) ?? []).map((id) => (
            <button key={id} className={`btn ghost ${selected.includes(id) ? "primary" : ""}`}
              onClick={() => toggleCompare(id)}>{id}</button>
          ))}
        </div>
        <div className="table-wrap">
          <table className="data">
            <thead><tr>
              <th>Dimension</th>
              {selected.map((id) => <th key={id}>{id}<br /><span className="muted small">{siteById(sitesQ.data ?? [], id)?.name}</span></th>)}
            </tr></thead>
            <tbody>
              {featsQ.loading ? (
                <tr><td colSpan={selected.length + 1}>Loading evidence…</td></tr>
              ) : (
                (featsQ.data?.[0]?.[1]?.labels ?? []).map((label, i) => (
                  <tr key={label}>
                    <td>{label}</td>
                    {featsQ.data!.map(([id, f]) => (
                      <td key={id} className="num">{f && f.raw[i] !== null && f.raw[i] !== undefined
                        ? (f.raw[i] as number).toPrecision(4) : <Missing />}</td>
                    ))}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </SectionTitle>

      <SectionTitle eyebrow="cross-body" title="Planet-to-planet (Moon ↔ Mars) mode">
        <p className="small muted" style={{ maxWidth: 680 }}>
          The engine also supports Moon→Mars comparisons under the same gates (crater record and
          geologic ages fuse Moon↔Mars only). Pick two targets to inspect their feature vectors —
          full cross-planet rankings ship in the research package.
        </p>
        <div className="row">
          <select value={multiTargets[0] ?? ""} onChange={(e) => setMultiTargets([e.target.value, multiTargets[1] ?? ""])}>
            <option value="">select Moon target…</option>
            {allTargets.filter((t) => t.body === "moon").map((t) => <option key={t.id} value={t.id}>{t.id} — {t.name}</option>)}
          </select>
          <select value={multiTargets[1] ?? ""} onChange={(e) => setMultiTargets([multiTargets[0] ?? "", e.target.value])}>
            <option value="">select Mars target…</option>
            {allTargets.filter((t) => t.body === "mars").map((t) => <option key={t.id} value={t.id}>{t.id} — {t.name}</option>)}
          </select>
        </div>
        {multiTargets.length === 2 && multiTargets[0] && multiTargets[1] && (
          <div className="grid cols-2" style={{ marginTop: 14 }}>
            {[multiTargets[0], multiTargets[1]].map((id) => {
              const fv = featsQ.data?.find(([k]) => k === id)?.[1];
              return (
                <div className="card" key={id}>
                  <h3>{id} — {siteById(sitesQ.data ?? [], id)?.name}</h3>
                  {fv ? <RadarChart labels={fv.labels} series={[{ name: id, color: id.startsWith("L") ? "#d9d9d2" : "#e07a5a", values: fv.norm }]} />
                    : <Missing />}
                </div>
              );
            })}
          </div>
        )}
      </SectionTitle>
    </div>
  );
}

// ------------------------------------------------------------------
export function ProvenancePage() {
  const { adapter } = useApi();
  const { go } = useNav();
  const provQ = useAsync(() => adapter.getProvenance(), [adapter]);
  const metaQ = useAsync(() => adapter.getEngineMeta(), [adapter]);
  if (provQ.loading) return <div className="page container"><Loading label="Loading provenance ledger…" /></div>;
  if (provQ.error) return <div className="page container"><ErrorBox message={provQ.error} onRetry={provQ.reload} />;</div>;
  const s = metaQ.data?.summary ?? {};
  return (
    <div className="page fade-in container">
      <SourceBanner />
      <div className="eyebrow">Stage 9 — data provenance</div>
      <h1>Transparent provenance for every layer</h1>
      <p className="small muted" style={{ maxWidth: 700 }}>
        Source, measurement type, units, resolution, availability and documented limitations for
        each evidence layer. Where data is missing or scientifically incomparable across bodies,
        the engine excludes it from fusion — and this ledger records that decision.
      </p>
      <div className="table-wrap section">
        <table className="data">
          <thead><tr>
            <th>Layer</th><th>Source</th><th>Measurement</th><th>Units</th><th>Resolution</th><th>Availability</th><th>Known limitations</th>
          </tr></thead>
          <tbody>
            {(provQ.data ?? []).map((p) => (
              <tr key={p.layer}>
                <td><b style={{ color: "var(--text-1)" }}>{p.layer}</b></td>
                <td className="small">{p.source}</td>
                <td className="small">{p.measurement}</td>
                <td className="num small">{p.units}</td>
                <td className="num small">{p.resolution}</td>
                <td className="small">{p.availability}</td>
                <td className="small">{p.limitation}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <SectionTitle eyebrow="engine run record" title="MERIDIAN full-corpus run">
        <div className="grid cols-4">
          <Stat v={String(s.n_targets ?? "—")} k="targets ranked" />
          <Stat v={`${Number(s.s_per_target ?? 0).toFixed(2)}s`} k="per target (3 arms + consensus)" />
          <Stat v={String(s.runtime_s ?? "—") + "s"} k="total corpus runtime" />
          <Stat v="17/17" k="mathematical-contract tests passing" />
        </div>
        <div className="notice" style={{ marginTop: 12 }}>
          Reproducibility: seed 20261114 · deterministic delete-1 jackknife (no RNG) · artifacts
          shipped in 04_EXPERIMENTAL_VALIDATION/ · source in 03_FINAL_UNIFIED_ALGORITHM/meridian_source.
        </div>
        <button className="btn ghost" style={{ marginTop: 12 }} onClick={() => go("about")}>How the engine works →</button>
      </SectionTitle>
    </div>
  );
}

// ------------------------------------------------------------------
export function AboutPage() {
  const { go } = useNav();
  return (
    <div className="page fade-in container">
      <SourceBanner />
      <div className="eyebrow">method & engine</div>
      <h1>MERIDIAN — the engine behind AnalogAtlas</h1>
      <p style={{ maxWidth: 760 }}>
        MERIDIAN (<b>M</b>ulti-<b>E</b>vidence <b>R</b>ank<b>I</b>ng with <b>D</b>omain-<b>I</b>ntegrated
        <b> A</b>greement <b>N</b>avigation) unifies the strongest audited ideas of five prior
        engines — PRISM, CALIPER, CAPER, ORCA and SAGE — behind a single chance-calibrated fusion.
      </p>

      <div className="grid cols-2 section">
        <div className="card">
          <h3>Five evidence channels</h3>
          <div className="stack small">
            <div><b>C1 Regime</b> (PRISM) — sqrt-JSD information geometry on slope-class compositions.</div>
            <div><b>C2 Profile</b> (CALIPER) — chance-normalized percentile profiles with measured chance constants.</div>
            <div><b>C3 Whitened</b> (CALIPER/CAPER) — Ledoit-Wolf Mahalanobis on the datum-free process block, with robust z-clipping.</div>
            <div><b>C4 Distribution</b> (CAPER/ORCA) — exact Wasserstein distances with pool-empirical nulls and GPD tails.</div>
            <div><b>C5 Gated proxies</b> (SAGE) — mineral/crater/age evidence admitted only where scientifically defined.</div>
          </div>
        </div>
        <div className="card">
          <h3>The unified null</h3>
          <p className="small">
            Every channel distance is divided by its measured pool RMS chance level, so
            <b> D = 1 means "exactly as different as a random terrestrial pair"</b>. The fused score
            S = 100·exp(−D) has an interpretable chance line at 100/e ≈ 36.8. This is why scores are
            comparable across targets without being probabilities.
          </p>
          <div className="kv" style={{ marginTop: 10 }}>
            <span className="k">FUSION</span><span className="v mono small">D² = Σ w·ρ·D_c² / Σ w·ρ</span>
            <span className="k">WEIGHTS</span><span className="v small">measured complementarity (1 − median |Spearman| between channel columns)</span>
            <span className="k">RELIABILITY</span><span className="v small">coverage × √(valid fractions) × posting-factor exp(−|ln ratio|/ln16)</span>
          </div>
        </div>
        <div className="card">
          <h3>Uncertainty, deterministically</h3>
          <p className="small">
            The delete-1 jackknife rebuilds the entire pool state for each of the 60 folds and
            re-ranks — byte-reproducible, no RNG. A Bayesian bootstrap (B=200) complements it.
            Per-pair feature-block stability is reported beside every distance.
          </p>
        </div>
        <div className="card">
          <h3>The Agreement Navigator</h3>
          <p className="small">
            Three arms rank each target: the full 5-channel fusion, the null-calibrated typicality
            view, and a lineage-faithful terrain arm. Their top-K lists are aggregated by
            agreement-weighted Borda (Jaccard@10 agreement) — so method-sensitive targets are
            surfaced honestly instead of hidden.
          </p>
        </div>
      </div>

      <div className="notice section">
        <b>Separation doctrine.</b> Illumination, ice access, thermal regime and hazards form the
        operational suitability index H — always reported beside similarity, never fused into it.
        BODY_GATED evidence (craters, geologic ages) is scientifically defined only Moon↔Mars and
        is excluded elsewhere by the comparability taxonomy — never imputed, never silently zeroed.
      </div>

      <div className="row section">
        <button className="btn primary" onClick={() => go("planets")}>Enter the explorer</button>
        <button className="btn ghost" onClick={() => go("provenance")}>Inspect data provenance</button>
      </div>
    </div>
  );
}
