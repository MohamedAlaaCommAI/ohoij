// ============================================================
// Pages 1-3: Landing, Planet Selection, Target Explorer
// ============================================================
import { useMemo, useState } from "react";
import { useApi } from "../services/adapterContext";
import { useAsync } from "../hooks/useAsync";
import { SourceBanner, Stat, Loading, ErrorBox, SectionTitle } from "../components/ui";
import { SiteMap } from "../charts/svg";
import { fmtCoord, Missing, bodyLabel, useNav } from "../app/state";
import type { Site } from "../types";

export function LandingPage() {
  const { go } = useNav();
  const { adapter } = useApi();
  const meta = useAsync(() => adapter.getEngineMeta(), [adapter]);
  return (
    <div className="page fade-in">
      <div className="hero">
        <div className="container" style={{ textAlign: "center" }}>
          <div className="eyebrow" style={{ justifyContent: "center" }}>NASA SPACE APPS CHALLENGE 2026</div>
          <h1>Identify Earth Locations that Analog<br />the Permanent Moon Base Locations<br />and Mars</h1>
          <p style={{ maxWidth: 720, margin: "18px auto" }}>
            AnalogAtlas is a scientific discovery platform that measures — site by site, feature by
            feature — how Earth's most extreme environments physically compare with candidate lunar
            base locations and Martian landing sites. Every similarity carries a calibrated null, an
            uncertainty statement, and a resolution disclosure. Nothing is decorative.
          </p>
          <div className="row" style={{ justifyContent: "center" }}>
            <button className="btn primary" onClick={() => go("planets")}>Begin the explorer</button>
            <button className="btn ghost" onClick={() => go("about")}>How the engine works</button>
          </div>
          <div className="hero-orbs">
            <div className="orb"><div className="sphere earth" /><div className="ring" /><div className="orb-label">Earth · 60-site pool</div></div>
            <div className="orb"><div className="sphere moon" /><div className="orb-label">Moon · 35 candidates</div></div>
            <div className="orb"><div className="sphere mars" /><div className="orb-label">Mars · 40 candidates</div></div>
          </div>
        </div>
      </div>

      <div className="container">
        <div className="grid cols-4">
          <Stat v={meta.data ? "135" : "…"} k="measured sites (60 E / 35 L / 40 M)" />
          <Stat v={meta.data ? String(meta.data.poolSize) : "…"} k="Earth candidates per ranking" />
          <Stat v="5" k="evidence channels (all ablatable)" />
          <Stat v="3" k="consensus arms (Agreement Navigator)" />
        </div>

        <SectionTitle eyebrow="The scientific problem" title="Why analogs decide mission outcomes">
          <div className="grid cols-2" style={{ marginTop: 12 }}>
            <div className="card">
              <h3>Testing hardware on this planet first</h3>
              <p>
                Earth serves as our accessible laboratory for technologies bound for the Moon and
                Mars. Drills, rovers, habitats and crew operations are validated in environments
                that physically resemble their destination — hyper-arid deserts, polar permafrost,
                volcanic terrains and impact structures.
              </p>
            </div>
            <div className="card">
              <h3>Similarity must be measurable, not rhetorical</h3>
              <p>
                Traditional analog lists are anecdotal. AnalogAtlas instead compares the measured
                terrain, composition and process evidence of every candidate against a chance-calibrated
                null: a score of the chance line means "no more similar than two random terrestrial
                sites". That is what makes the ranking scientifically defensible.
              </p>
            </div>
            <div className="card">
              <h3>Uncertainty is a deliverable</h3>
              <p>
                Every ranking ships with a deterministic delete-1 jackknife posterior and a Bayesian
                bootstrap: you see how often each analog remains rank-1 when the pool itself is
                perturbed. Where the evidence is missing or incomparable, the interface says so
                explicitly instead of inventing a number.
              </p>
            </div>
            <div className="card">
              <h3>Similarity and suitability stay separate</h3>
              <p>
                Illumination, ice access, thermal regime and landing hazards are reported on a
                second axis — the operational suitability index — and never mixed into the similarity
                score. The decision plane shows both, so trade-offs are visible instead of hidden.
              </p>
            </div>
          </div>
        </SectionTitle>
      </div>
    </div>
  );
}

export function PlanetSelectPage() {
  const { go, setPlanet } = useNav();
  return (
    <div className="page fade-in container">
      <SourceBanner />
      <div className="eyebrow">Stage 2 — planet selection</div>
      <h1>Select the planetary track</h1>
      <p style={{ maxWidth: 640 }}>
        Each track ranks the measured Earth pool — the 60-site baseline or the 529-site expanded
        pool (v1.1, with 469 expanded survey windows) — against a different planetary
        candidate set. The Moon track covers landing and permanent-base candidates including the
        lunar south polar region (35 baseline sites plus 8 high-resolution Barker LOLA targets);
        the Mars track covers landing and habitation sites (40 baseline plus 4 CTX-DTM targets).
        The evidence model adapts per body — e.g. the crater record is gated Moon↔Mars only.
      </p>
      <div className="grid cols-2" style={{ marginTop: 26 }}>
        {([
          { body: "moon", title: "Moon", sub: "35 + 8 high-resolution targets", desc: "Apollo-class mare sites, south-polar candidates (Mons Mouton, Malapert-class), Copernicus region. Mineralogy from Kaguya MI; ice favorability as a suitability stream. The Barker LOLA 5 m south-polar targets (NASA/USGS) carry reduced feature support in the expanded pool.", cls: "sphere moon" },
          { body: "mars", title: "Mars", sub: "40 + 4 high-resolution targets", desc: "Jezero, Gale, Mawrth Vallis, Olympus Mons and more. MOLA 463 m posting with effective-resolution discipline; CTX-refined windows for flagship sites. The MRO CTX controlled-DTM targets (Gale, Jezero, Meridiani, Utopia) carry reduced feature support in the expanded pool.", cls: "sphere mars" },
        ] as const).map((p) => (
          <div key={p.body} className="card planet-card clickable" onClick={() => { setPlanet(p.body); go("explorer"); }}>
            <div className={`sphere-lg ${p.cls}`} />
            <h2 style={{ marginBottom: 2 }}>{p.title}</h2>
            <div className="mono-chip" style={{ marginBottom: 8 }}>{p.sub.toUpperCase()}</div>
            <p className="small">{p.desc}</p>
            <button className="btn primary" style={{ marginTop: 10 }}>Enter {p.title} track →</button>
          </div>
        ))}
      </div>
    </div>
  );
}

export function ExplorerPage() {
  const { adapter } = useApi();
  const { planet, setTargetId, go, targetId, setPlanet } = useNav();
  const { data: sites, error, loading, reload } = useAsync(() => adapter.listSites(), [adapter]);
  const [query, setQuery] = useState("");
  const [bodyFilter, setBodyFilter] = useState<string>("auto");

  const filtered = useMemo(() => {
    if (!sites) return [];
    const q = query.trim().toLowerCase();
    return sites.filter((s: Site) => {
      const body = bodyFilter === "auto" ? (planet ?? "moon") : bodyFilter;
      if (s.body !== body) return false;
      if (!q) return true;
      return s.id.toLowerCase().includes(q) || s.name.toLowerCase().includes(q)
        || (s.geomorphology ?? "").toLowerCase().includes(q);
    });
  }, [sites, query, bodyFilter, planet]);

  if (loading) return <div className="page container"><Loading label="Loading site registry…" /></div>;
  if (error) return <div className="page container"><ErrorBox message={error} onRetry={reload} /></div>;

  return (
    <div className="page fade-in container">
      <SourceBanner />
      <div className="row spread" style={{ alignItems: "baseline" }}>
        <div>
          <div className="eyebrow">Stage 3 — target explorer</div>
          <h1>Target Explorer</h1>
        </div>
        <div className="row">
          {(["moon", "mars", "earth"] as const).map((b) => (
            <button key={b} className={`btn ghost ${bodyFilter === b ? "primary" : ""}`}
              onClick={() => { setBodyFilter(b); if (b !== "earth") setPlanet(b); }}>
              {bodyLabel[b]} {b !== "earth" ? "targets" : "pool"}
            </button>
          ))}
        </div>
      </div>
      <div className="row" style={{ margin: "14px 0" }}>
        <input type="text" placeholder="Search by id, name or terrain type…" value={query}
          onChange={(e) => setQuery(e.target.value)} style={{ flex: 1, minWidth: 220 }} />
        <span className="mono-chip">{filtered.length} sites shown</span>
      </div>

      <SiteMap sites={filtered.map((s) => ({ id: s.id, lat: s.lat, lon: s.lon, body: s.body, name: s.name }))}
        highlight={targetId} onPick={(id) => { setTargetId(id); go("profile"); }} />

      <div className="grid cols-3" style={{ marginTop: 18 }}>
        {filtered.map((s) => (
          <div key={s.id} className="card clickable" onClick={() => { setTargetId(s.id); go("profile"); }}>
            <div className="card-title">
              <h3 style={{ margin: 0 }}>{s.id}</h3>
              <span className="badge">{bodyLabel[s.body]}</span>
            </div>
            <div style={{ color: "var(--text-1)", margin: "4px 0" }}>{s.name}</div>
            <div className="kv" style={{ marginTop: 8 }}>
              <span className="k">COORD</span><span className="v mono">{fmtCoord(s.lat, s.lon)}</span>
              <span className="k">POSTING</span><span className="v mono">{s.posting_m} m</span>
              <span className="k">TERRAIN</span>
              <span className="v small">{s.geomorphology ?? <Missing label="not documented" />}</span>
            </div>
            {s.quality === "MOCK" && <div style={{ marginTop: 8 }}><span className="badge gold">MOCK RECORD</span></div>}
          </div>
        ))}
      </div>
    </div>
  );
}
