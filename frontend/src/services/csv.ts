// ============================================================
// CSV export — client-side export of ranking / comparison data.
// Marks the adapter source in the header comment of every file.
// ============================================================

import type { AnalogEntry, Site } from "../types";

function toCsv(rows: (string | number | null)[][]): string {
  return rows
    .map((r) =>
      r
        .map((c) => {
          const s = c === null || c === undefined ? "" : String(c);
          return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
        })
        .join(",")
    )
    .join("\n");
}

export function rankingsToCsv(
  target: Site,
  analogs: AnalogEntry[],
  siteById: Record<string, Site>,
  source: string
): string {
  const header = [
    "# AnalogAtlas ranking export", `# adapter_source: ${source}`,
    `# target: ${target.id} ${target.name} (${target.body})`,
    "# S = 100*exp(-D) is a pool-relative similarity score, NOT a probability; chance line 36.8",
    "# H is the operational suitability index (0-1), reported separately — never fused into S",
  ];
  const body = [
    ["rank", "site_id", "site_name", "body", "D_distance", "S_similarity", "H_suitability",
     "quadrant", "rank_typicality_arm", "rank_terrain_minimal_arm", "consensus_score", "lat", "lon"].join(","),
    ...analogs.map((a) => {
      const s = siteById[a.id];
      return [
        a.rank, a.id, s?.name ?? "", s?.body ?? "", a.D, a.S, a.H, a.quadrant,
        a.rankTyp, a.rankMin, a.consensus, s?.lat ?? "", s?.lon ?? "",
      ].join(",");
    }),
  ];
  return [...header, ...body].join("\n");
}

export function downloadCsv(filename: string, csv: string): void {
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
