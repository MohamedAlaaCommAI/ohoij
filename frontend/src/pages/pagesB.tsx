// ============================================================
// Pages 4-6: Target Profile, Earth Analog Ranking, Fidelity
// ============================================================
import { useMemo, useState } from "react";
import { useApi } from "../services/adapterContext";
import { useAsync } from "../hooks/useAsync";
import { SourceBanner, Loading, ErrorBox, EmptyState, SectionTitle, ScoreBar, Stat } from "../components/ui";
import { RadarChart, DecisionPlane, HBar } from "../charts/svg";
import { fmtCoord, Missing, bodyLabel, quadrantBadge, siteById, useNav } from "../app/state";
import { rankingsToCsv, downloadCsv } from "../services/csv";
import type { AnalogEntry } from "../types";

export function TargetProfilePage() {
  const { adapter } = useApi();
  const { targetId, go, sites: cachedSites } = useNav();
  const sitesQ = useAsync(() => adapter.listSites(), [adapter]);
  const featQ = useAsync(
    () => (targetId ? adapter.getFeatures(targetId) : Promise.resolve(null)), [adapter, targetId]);
  const rankQ = useAsync(
    () => (targetId ? adapter.getTargetRanking(targetId) : Promise.resolve(null)), [adapter, targetId]);
  const uncQ = useAsync(
    () => (targetId ? adapter.getUncertainty(targetId) : Promise.resolve(null)), [adapter, targetId]);

  const site = useMemo(() => {
    if (sitesQ.data && targetId) return siteById(sitesQ.data, targetId);
    if (cachedSites && targetId) return siteById(cachedSites, targetId);
    return undefined;
  }, [sitesQ.data, cachedSites, targetId]);

  if (!targetId) {
    return (
      <div className="page container fade-in">
        <EmptyState title="No target selected" hint="Open the Target Explorer and pick a site first." />
        <button className="btn primary" onClick={() => go("explorer")} style={{ marginTop: 14 }}>Go to Explorer</button>
      </div>
    );
  }
  if (sitesQ.loading) return <div className="page container"><Loading label="Loading target profile…" /></div>;
  if (sitesQ.error) return <div className="page container"><ErrorBox message={sitesQ.error} onRetry={sitesQ.reload} />;</div>;
  if (!site) return <div className="page container"><EmptyState title={`Target ${targetId} not found in this adapter`} /></div>;

  const fv = featQ.data;
  const posterior = uncQ.data;

  return (
    <div className="page fade-in container">
      <SourceBanner />
      <div className="row spread" style={{ alignItems: "baseline" }}>
        <div>
          <div className="eyebrow">Stage 4 — target site profile</div>
          <h1>{site.id} · {site.name}</h1>
          <div className="row" style={{ marginTop: 6 }}>
            <span className="badge blue">{bodyLabel[site.body]}</span>
            <span className="badge">{fmtCoord(site.lat, site.lon)}</span>
            <span className="badge">posting {site.posting_m} m</span>
            {site.validFrac !== null
              ? <span className="badge green">valid pixels {Math.round(site.validFrac * 100)}%</span>
              : <span className="badge missing">valid fraction missing</span>}
          </div>
        </div>
        {site.body !== "earth" && (
          <button className="btn primary" onClick={() => go("ranking")}>View Earth analog ranking →</button>
        )}
      </div>

      <div className="grid cols-2 section">
        <div className="card">
          <h3>Geology</h3>
          {site.geology ? <p className="small">{site.geology}</p> : <Missing />}
          <h3 style={{ marginTop: 14 }}>Geomorphology</h3>
          {site.geomorphology ? <p className="small">{site.geomorphology}</p> : <Missing />}
        </div>
        <div className="card">
          <h3>Measurement support</h3>
          <div className="kv">
            <span className="k">DEM POSTING</span><span className="v mono">{site.posting_m} m (effective-resolution tracked)</span>
            <span className="k">WINDOW</span><span className="v mono">12 km × 12 km (AEQD corpus protocol)</span>
            <span className="k">QUALITY</span><span className="v">{site.quality}</span>
            <span className="k">PROVENANCE</span><span className="v small"><a onClick={() => go("provenance")} style={{ cursor: "pointer" }}>open data provenance ledger →</a></span>
          </div>
          <div className="notice" style={{ marginTop: 12 }}>
            Wavelength bands are admitted pairwise: a feature is compared only where BOTH windows
            physically sample its wavelength (κ=2 Nyquist-class rule). Unresolvable bands are
            reported as incomparable — never as a mismatch or a zero.
          </div>
        </div>
      </div>

      <SectionTitle eyebrow="Terrain evidence" title="Fidelity vector">
        {fv ? (
          <div className="grid cols-2">
            <div className="card">
              <RadarChart labels={fv.labels} series={[{ name: site.id, color: "#d9b26a", values: fv.norm }]} />
            </div>
            <div className="card">
              <h3>Physical values (corpus-normalized display)</h3>
              {fv.raw.map((v, i) => (
                <HBar key={i} label={fv.labels[i]} value={v} max={v !== null ? Math.max(v * 1.6, Math.abs(v) + 1) : 1} missing={v === null} />
              ))}
              <p className="small muted">null values render as MISSING — unavailable evidence is never displayed as a measured value.</p>
            </div>
          </div>
        ) : featQ.loading ? <Loading /> : <EmptyState title="Feature vector unavailable for this site in the current adapter" />}
      </SectionTitle>

      {posterior && posterior.length > 0 && (
        <SectionTitle eyebrow="Uncertainty" title="Delete-1 jackknife posterior (deterministic)">
          <div className="card">
            <div className="table-wrap">
              <table className="data">
                <thead><tr>
                  <th>Analog</th><th>Point rank</th><th>Posterior mean rank</th><th>P(rank 1)</th><th>90% rank interval</th>
                </tr></thead>
                <tbody>
                  {posterior.map((p) => (
                    <tr key={p.id}>
                      <td className="num">{p.id}</td>
                      <td className="num">{p.pointRank}</td>
                      <td className="num">{p.meanRank}</td>
                      <td className="num">{p.pRank1.toFixed(2)}</td>
                      <td className="num">[{p.ci90[0].toFixed(1)}, {p.ci90[1].toFixed(1)}]</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </SectionTitle>
      )}

      {rankQ.data && (
        <SectionTitle eyebrow="Next step" title={`Top Earth analogs for ${site.id}`}>
          <div className="row">
            {rankQ.data.analogs.slice(0, 5).map((a) => (
              <button key={a.id} className="btn ghost" onClick={() => { go("ranking"); }}>
                #{a.rank} {a.id} · S {a.S?.toFixed(1) ?? "—"}
              </button>
            ))}
          </div>
        </SectionTitle>
      )}
    </div>
  );
}

// ------------------------------------------------------------------
const fmtTau = (v: number | null | undefined) =>
  (v === null || v === undefined || !Number.isFinite(v)) ? "—" : v.toFixed(2);

export function RankingPage() {
  const { adapter } = useApi();
  const { targetId, go, setSelectedAnalog, compareList, toggleCompare } = useNav();
  const sitesQ = useAsync(() => adapter.listSites(), [adapter]);
  const rankQ = useAsync(
    () => (targetId ? adapter.getTargetRanking(targetId) : Promise.resolve(null)), [adapter, targetId]);
  const expQ = useAsync(
    () => (targetId ? (adapter.getExpandedRanking?.(targetId) ?? Promise.resolve(null)) : Promise.resolve(null)),
    [adapter, targetId]);
  const metaQ = useAsync(() => adapter.getEngineMeta(), [adapter]);
  const [sortKey, setSortKey] = useState<"rank" | "S" | "H" | "consensus">("rank");
  const [onlyFavorable, setOnlyFavorable] = useState(false);

  const siteByIdFn = (id: string) => siteById(sitesQ.data ?? [], id);
  const target = targetId ? siteByIdFn(targetId) : undefined;

  const rows: AnalogEntry[] = useMemo(() => {
    let a = rankQ.data?.analogs ? [...rankQ.data.analogs] : [];
    if (onlyFavorable) a = a.filter((x) => x.H !== null && x.H >= 0.5);
    const key = sortKey;
    a.sort((p, q) => {
      if (key === "rank") return p.rank - q.rank;
      if (key === "S") return (q.S ?? -1) - (p.S ?? -1);
      if (key === "H") return (q.H ?? -1) - (p.H ?? -1);
      return (p.consensus ?? 99) - (q.consensus ?? 99);
    });
    return a;
  }, [rankQ.data, sortKey, onlyFavorable]);

  if (rankQ.loading || sitesQ.loading) return <div className="page container"><Loading label="Loading ranking…" /></div>;
  if (rankQ.error) return <div className="page container"><ErrorBox message={rankQ.error} onRetry={rankQ.reload} />;</div>;
  if (!rankQ.data || !target) {
    return (
      <div className="page container fade-in">
        <EmptyState title="No ranking available" hint="Select a Moon or Mars target in the explorer; Earth-pool members have no cross-body ranking." />
        <button className="btn primary" onClick={() => go("explorer")} style={{ marginTop: 14 }}>Go to Explorer</button>
      </div>
    );
  }

  const chance = metaQ.data?.chanceLine ?? 36.7944;
  const arms = rankQ.data.top1Arms;

  return (
    <div className="page fade-in container">
      <SourceBanner />
      <div className="row spread" style={{ alignItems: "baseline" }}>
        <div>
          <div className="eyebrow">Stage 5 — earth analog ranking</div>
          <h1>Earth analogs for {target.id} · {target.name}</h1>
          <p className="small muted">
            D is the fused chance-calibrated distance (D = 1 ⇒ as different as a random terrestrial pair).
            S = 100·exp(−D) is a similarity SCORE — it is not a probability. H is the operational
            suitability index, reported separately.
          </p>
        </div>
        <button className="btn primary" onClick={() => {
          const csv = rankingsToCsv(target, rankQ.data!.analogs,
            Object.fromEntries((sitesQ.data ?? []).map((s) => [s.id, s])), adapter.source);
          downloadCsv(`analogatlas_ranking_${target.id}.csv`, csv);
        }}>⬇ Export ranking CSV</button>
      </div>

      <div className="grid cols-4 section">
        <Stat v={rankQ.data.analogs.length} k="candidates ranked (full pool)" />
        <Stat v={rankQ.data.analogs[0]?.id ?? "—"} k="top analog (full arm)" />
        <Stat v={arms?.top1_consensus ?? "—"} k="Agreement Navigator consensus top-1" />
        <Stat v={chance.toFixed(1)} k="chance line S = 100/e" />
      </div>

      {arms && (
        <div className="notice" style={{ marginTop: 4 }}>
          <b>Arm agreement:</b> full → {arms.top1_full}, typicality → {arms.top1_typ},
          terrain-minimal → {arms.top1_min}, consensus → {arms.top1_consensus}.
          &nbsp;Top-10 Kendall τ: full↔typicality {fmtTau(rankQ.data.armTau?.tau_full_vs_typ)},
          full↔minimal {fmtTau(rankQ.data.armTau?.tau_full_vs_min)}.
          Null-calibrated arms compress mid-range differences (documented behavior) — the
          Agreement Navigator therefore aggregates decision-relevant top-K lists.
        </div>
      )}

      {expQ.data && (
        <div className="section">
          <SectionTitle eyebrow="expanded pool — v1.1 integration"
            title={`Expanded-pool ranking · ${expQ.data.analogs.length} shown of ${(expQ.data as unknown as { poolSize?: number }).poolSize ?? 529} Earth windows`}>
            <div className="notice" style={{ marginBottom: 10 }}>
              <b>What this is:</b> the SAME MERIDIAN engine re-fit on the expanded pool — the
              60 baseline sites plus 469 expanded survey windows
              (Copernicus GLO-30, 12-km windows, 30 m grid; per-dataset provenance in
              references/DATA_PROVENANCE.csv). Pool state (scales, chance constants, whitening,
              weights) was RECALIBRATED on the expanded pool; the mathematics is unchanged.
              Feature support on expanded rows is reduced to the definition-verified subset
              (relief, slope median/P90, 150 m roughness, slope distribution); MERIDIAN's
              admission charges everything else at the chance distance — no imputation, and the
              46/67 contract tiers are unchanged. This table is not comparable to the baseline
              ranking above in absolute terms: the chance line moves with the pool.
            </div>
            <div className="card" style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 13 }}>
                <thead>
                  <tr>
                    {["rank", "candidate", "S", "D", "typ.", "min.", "quadrant"].map((h) => (
                      <th key={h} style={{ textAlign: "left", padding: "6px 10px", borderBottom: "1px solid var(--border, #2a3550)" }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {expQ.data.analogs.map((a) => (
                    <tr key={a.id}>
                      <td style={{ padding: "6px 10px" }}>{a.rank}</td>
                      <td style={{ padding: "6px 10px" }}>
                        <button className="btn ghost" onClick={() => { setSelectedAnalog(a.id); go("profile"); }}>
                          {a.id}
                        </button>
                        <span className="small muted" style={{ marginLeft: 8 }}>
                          {(a as unknown as { name?: string }).name ?? ""}
                        </span>
                      </td>
                      <td style={{ padding: "6px 10px" }}>{a.S?.toFixed(2) ?? <Missing />}</td>
                      <td style={{ padding: "6px 10px" }}>{a.D?.toFixed(4) ?? <Missing />}</td>
                      <td style={{ padding: "6px 10px" }}>{a.rankTyp}</td>
                      <td style={{ padding: "6px 10px" }}>{a.rankMin}</td>
                      <td style={{ padding: "6px 10px" }}>{a.quadrant}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="small muted" style={{ marginTop: 8 }}>
              Cross-pool calibration (expanded pipeline vs baseline pipeline, same-source GLO-30): identical
              Death Valley window relief delta 0.02%; median relative deltas for near pairs —
              relief 5.7%, slope median 12.5%, slope P90 9.8%, 150 m roughness 62.3%
              (placement-sensitive by design; wavelength-tagged). Candidate profiles open with a
              reduced-support notice: full fidelity vectors remain a baseline-pool capability.
            </p>
          </SectionTitle>
        </div>
      )}

      <div className="row section" style={{ justifyContent: "space-between" }}>
        <div className="row">
          <span className="mono-chip">SORT</span>
          {([["rank", "Engine rank"], ["S", "Similarity S"], ["H", "Suitability H"], ["consensus", "Consensus"]] as const).map(([k, l]) => (
            <button key={k} className={`btn ghost ${sortKey === k ? "primary" : ""}`} onClick={() => setSortKey(k)}>{l}</button>
          ))}
        </div>
        <label className="row small" style={{ cursor: "pointer" }}>
          <input type="checkbox" checked={onlyFavorable} onChange={(e) => setOnlyFavorable(e.target.checked)} />
          only favorable-quadrant candidates (H ≥ 0.5)
        </label>
      </div>

      <div className="grid cols-2">
        <div className="table-wrap">
          <table className="data">
            <thead><tr>
              <th>#</th><th>Earth analog</th><th>S score</th><th>H suit.</th><th>Quadrant</th>
              <th>Arm ranks (typ / min)</th><th>Compare</th><th>Profile</th>
            </tr></thead>
            <tbody>
              {rows.map((a) => {
                const s = siteByIdFn(a.id);
                const qb = quadrantBadge(a.quadrant);
                return (
                  <tr key={a.id}>
                    <td className="num rank-medal">{a.rank}</td>
                    <td><b style={{ color: "var(--text-1)" }}>{a.id}</b><br /><span className="small muted">{s?.name ?? ""}</span></td>
                    <td className="num" style={{ minWidth: 120 }}>
                      {a.S ?? <Missing label="not scored" />}
                      <ScoreBar value={a.S} />
                    </td>
                    <td className="num">{a.H?.toFixed(2) ?? <Missing />}</td>
                    <td><span className={qb.cls}>{qb.label}</span></td>
                    <td className="num">{a.rankTyp} / {a.rankMin}</td>
                    <td>
                      <input type="checkbox" checked={compareList.includes(a.id)}
                        onChange={() => toggleCompare(a.id)} aria-label={`compare ${a.id}`} />
                    </td>
                    <td><button className="btn ghost" onClick={() => { setSelectedAnalog(a.id); go("profile"); }}>open</button></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        <div className="card">
          <h3>Similarity × suitability decision plane</h3>
          <p className="small muted">
            Orange = top-5 by engine rank. Upper-right quadrant: strong analog AND operationally
            favorable. Similarity is never mixed with suitability.
          </p>
          <DecisionPlane targetLabel={target.id}
            points={rankQ.data.analogs.map((a) => ({ id: a.id, S: a.S, H: a.H, top: a.rank <= 5 }))} />
        </div>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------
export function FidelityPage() {
  const { adapter } = useApi();
  const { targetId, selectedAnalog, setSelectedAnalog, go } = useNav();
  const rankQ = useAsync(() => (targetId ? adapter.getTargetRanking(targetId) : Promise.resolve(null)), [adapter, targetId]);
  const topAnalogs = rankQ.data?.analogs.slice(0, 6) ?? [];
  const analog = selectedAnalog ?? topAnalogs[0]?.id ?? null;
  const fT = useAsync(() => (targetId ? adapter.getFeatures(targetId) : Promise.resolve(null)), [adapter, targetId]);
  const fA = useAsync(() => (analog ? adapter.getFeatures(analog) : Promise.resolve(null)), [adapter, analog]);
  if (!targetId) {
    return (
      <div className="page container fade-in">
        <EmptyState title="Pick a target first" hint="Fidelity profiles compare a planetary target with its Earth analogs." />
        <button className="btn primary" onClick={() => go("explorer")} style={{ marginTop: 14 }}>Go to Explorer</button>
      </div>
    );
  }
  if (rankQ.loading) return <div className="page container"><Loading /></div>;

  return (
    <div className="page fade-in container">
      <SourceBanner />
      <div className="eyebrow">Stage 6 — fidelity profiles</div>
      <h1>Multidimensional comparison — {targetId} vs Earth analogs</h1>
      <div className="row" style={{ margin: "12px 0" }}>
        <span className="mono-chip">COMPARE WITH:</span>
        {topAnalogs.map((a) => (
          <button key={a.id} className={`btn ghost ${analog === a.id ? "primary" : ""}`}
            onClick={() => setSelectedAnalog(a.id)}>
            #{a.rank} {a.id}
          </button>
        ))}
        {topAnalogs.length === 0 && <span className="badge missing">no ranking for this adapter</span>}
      </div>

      <div className="grid cols-2">
        <div className="card">
          <h3>Fidelity radar (corpus-normalized, 14 dimensions)</h3>
          {fT.data && fA.data ? (
            <RadarChart labels={fT.data.labels} series={[
              { name: targetId, color: "#d9b26a", values: fT.data.norm },
              { name: analog ?? "analog", color: "#6fa8dc", values: fA.data.norm },
            ]} />
          ) : (fT.loading || fA.loading) ? <Loading /> : <EmptyState title="Feature vectors unavailable" />}
          <div className="row" style={{ marginTop: 8 }}>
            <span className="badge gold">{targetId}</span>
            <span className="badge blue">{analog ?? "—"}</span>
            <span className="small muted">null values leave gaps — never zeros</span>
          </div>
        </div>
        <div className="card">
          <h3>Physical evidence ({analog ?? "—"})</h3>
          {fA.data ? (
            fA.data.raw.map((v, i) => (
              <HBar key={i} label={fA.data!.labels[i]} value={v}
                max={v !== null ? Math.max(v * 1.6, Math.abs(v) + 1) : 1} missing={v === null} />
            ))
          ) : <EmptyState title="No physical values in current adapter" />}
          <div className="notice" style={{ marginTop: 10 }}>
            Bars show the candidate's own physical values. Availability and comparability of each
            domain are documented on the Data Provenance page; BODY_GATED evidence (craters,
            geologic ages) is excluded from cross-body fusion by design.
          </div>
        </div>
      </div>
    </div>
  );
}
