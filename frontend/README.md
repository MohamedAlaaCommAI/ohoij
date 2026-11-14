# AnalogAtlas — Frontend (React + TypeScript + Vite)

Premium dark scientific interface for the AnalogAtlas planetary analog discovery platform
(NASA Space Apps Challenge 2026: “Identify Earth Locations that Analog the Permanent Moon
Base Locations and Mars”).

## What makes this build special
This frontend ships **connected to the real MERIDIAN engine output** — the executed full-corpus
run (75 planetary targets × 60-site Earth pool, 3 consensus arms, jackknife posteriors, seed
20261114) is baked in as a static dataset module (`src/data/meridianResults.ts`). Every screen
carries a provenance banner: **REAL MERIDIAN ENGINE OUTPUT**.

A fully **MOCK adapter** is included and switchable (header toggle or `?mode=mock`) as part
of the provenance-labeling policy — clearly labeled “MOCK — DEMONSTRATION DATA ONLY”, with
synthetic values, so the app can be demonstrated without the dataset and the adapter swap
contract is exercised end-to-end.

## Run it
```bash
npm install
npm run dev          # dev server
npm run build        # production build -> dist/
npm run preview      # serve the production build
```
The production build is a fully static bundle (~634 KB JS incl. the baked-in results, 8 KB CSS) — host `dist/` anywhere. Regenerate the data module from repository artifacts with `python pipelines/gen_frontend_data.py` (run from the repository root).

## Architecture
```
src/
  types.ts                     domain types (Site, AnalogEntry, TargetRanking, …)
  app/state.tsx                navigation state, helpers (quadrant badges, MISSING semantics)
  services/
    apiAdapter.ts              THE adapter interface + documented backend contract
    realAdapter.ts             REAL MERIDIAN output adapter (baked-in dataset)
    mockAdapter.ts             MOCK demonstration adapter (clearly labeled)
    adapterContext.tsx         single switch point (AdapterProvider / useApi)
    apiClient.ts               transport abstraction (latency simulation, timeout)
    provenanceLedger.ts        the transparency ledger rendered on the Provenance page
    csv.ts                     CSV export (provenance-annotated)
  data/meridianResults.ts      REAL engine output (135 baseline sites + 481 expanded-pool
                               records, 75 baseline + 87 expanded rankings, 4 posteriors)
  components/ui.tsx            design-system components (cards, badges, stat tiles, states)
  charts/svg.tsx               hand-rolled SVG: radar (null-aware), site map, decision plane
  hooks/useAsync.ts            loading / error / empty handling
  pages/pagesA|B|C.tsx         the 10-stage user journey
```

## User journey (all 10 stages implemented)
1. **Landing** — scientific problem, capabilities, Earth–Moon–Mars relationship
2. **Planet selection** — Moon / Mars tracks with visual differentiation
3. **Target explorer** — search, filter, browse 135-site registry, equirectangular map with real coordinates
4. **Target profile** — overview, coordinates, terrain, geology, measurement support; missing data rendered as MISSING, never as a value
5. **Earth analog ranking** — real MERIDIAN rankings: D, S, H, quadrants, arm ranks, Agreement Navigator consensus, sort/filter, CSV export
6. **Fidelity profiles** — 14-dimension null-aware radar vs any top analog + physical evidence bars
7. **Analog portfolio** — complementary selections with role/contribution/redundancy (distinct from ranking)
8. **Scientific comparison** — target vs multiple analogs; Moon↔Mars mode; MISSING cells
9. **Data provenance** — source/measurement/units/resolution/availability/limitations per layer
10. **Export** — provenance-annotated CSV downloads (similarity explicitly marked not-a-probability)

## Scientific integrity guarantees (enforced in UI code)
- S = 100·exp(−D) is labeled a similarity score, never a probability; the chance line 36.8 is explained
- Similarity and suitability are rendered on separate axes (decision plane), never fused
- Missing/incomparable evidence renders as MISSING / incomparable — never as 0
- Every data surface shows its adapter provenance (REAL vs MOCK)
- No scientific values are hardcoded in components — all data flows through the adapter

## Screenshots
See `docs/*.png` (landing, planets, explorer, profile, ranking, fidelity, portfolio,
comparison, provenance, method, mobile).

## Backend swap path
Implement `HttpApiAdapter implements ApiAdapter` with the endpoints documented in
`src/services/apiAdapter.ts`; flip one line in `adapterContext.tsx`. No UI changes required.
