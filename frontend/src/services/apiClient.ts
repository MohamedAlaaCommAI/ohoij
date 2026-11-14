// ============================================================
// API client — the single outbound data access point.
// Currently resolves the baked-in real dataset synchronously;
// when the scientific backend ships, swap transport here.
// ============================================================

export interface FetchOptions {
  timeoutMs?: number;
}

/**
 * Minimal transport abstraction. The real MERIDIAN results are baked in at
 * build time (offline-capable demo); a deployed backend would replace the
 * resolver body with fetch() calls to the documented endpoints (see
 * services/apiAdapter.ts for the expected contract).
 */
export async function apiFetch<T>(resolver: () => T, opts: FetchOptions = {}): Promise<T> {
  const timeout = opts.timeoutMs ?? 5000;
  // simulate transport latency so loading states are exercised honestly
  await new Promise((r) => setTimeout(r, Math.min(120, timeout / 4)));
  return resolver();
}
