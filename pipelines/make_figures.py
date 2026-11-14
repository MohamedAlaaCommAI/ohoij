"""Generate key figures from the full experiment artifacts into the package."""
import json
from pathlib import Path

import matplotlib
import matplotlib.font_manager as fm
import numpy as np
import pandas as pd

for _fp in ('/usr/share/fonts/truetype/chinese/NotoSansSC-Regular.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
    try:
        fm.fontManager.addfont(_fp)
    except Exception:
        pass
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['Noto Sans SC', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

REPO = Path(__file__).resolve().parents[1]
RUNS = REPO / "evidence" / "experiment_results" / "baseline_run"
BASELINE_RANKINGS = REPO / "meridian" / "data" / "baseline_runs" / "rankings_full_corpus.csv"
VIZ = REPO / "evidence" / "figures"
VIZ.mkdir(parents=True, exist_ok=True)

# ---------- Fig 1: top-1 consensus map (all 75 targets) ----------
rk = pd.read_csv(BASELINE_RANKINGS)
cons = pd.read_csv(RUNS / "consensus_summary.csv")
lat = pd.read_csv(REPO / "datasets" / "metadata" / "site_summary.csv")
names = dict(zip(lat["site_id"], lat["site_name"]))
fig, ax = plt.subplots(figsize=(11, 5.5), constrained_layout=True)
colors = {"moon": "#7f8fbf", "mars": "#c96a4a"}
for body, sub in cons.groupby(cons["target"].str.startswith("L").map({True: "moon", False: "mars"})):
    xs = [lat.loc[lat.site_id == t, "longitude"].iloc[0] for t in sub["target"]]
    ys = [lat.loc[lat.site_id == t, "latitude"].iloc[0] for t in sub["target"]]
    ax.scatter(xs, ys, s=42, c=colors[body], label=f"{body} targets ({len(sub)})", alpha=0.85, edgecolors="k", linewidths=0.4)
ax.axhline(0, color="#999", lw=0.5); ax.axvline(0, color="#999", lw=0.5)
ax.set_xlabel("Longitude (deg)"); ax.set_ylabel("Latitude (deg)")
ax.set_title("MERIDIAN Agreement Navigator — 75 planetary targets (consensus top-1 marked)")
for _, r in cons.iterrows():
    if r["top1_consensus"] in ("E056", "E007", "E008", "E049", "E009"):
        ax.annotate(r["top1_consensus"], (lat.loc[lat.site_id == r["target"], "longitude"].iloc[0],
                                          lat.loc[lat.site_id == r["target"], "latitude"].iloc[0]),
                    fontsize=5.5, alpha=0.7)
ax.legend(loc="upper left", fontsize=8)
ax.grid(alpha=0.2)
fig.savefig(VIZ / "consensus_targets_map.png", dpi=140)
plt.close(fig)

# ---------- Fig 2: decision plane for flagship targets ----------
flag = ["L018", "M001", "M002", "L022"]
fig, axes = plt.subplots(2, 2, figsize=(11, 8.5), constrained_layout=True)
for ax, tid in zip(axes.ravel(), flag):
    sub = rk[rk["target"] == tid]
    ax.scatter(sub["H_suitability"], sub["S_full"], c="#4878a8", s=18, alpha=0.75)
    top = sub.nsmallest(5, "rank_full")
    ax.scatter(top["H_suitability"], top["S_full"], c="#c96a4a", s=40, zorder=3)
    for _, r in top.iterrows():
        ax.annotate(r["candidate"], (r["H_suitability"], r["S_full"]), fontsize=6.5,
                    xytext=(3, 3), textcoords="offset points")
    ax.axhline(36.7944, color="#888", ls="--", lw=0.8)
    ax.text(0.02, 36.7944 + 1, "chance line S=36.8", fontsize=6, color="#666")
    ax.set_xlabel("Suitability H (hazard-aware, 0-1)")
    ax.set_ylabel("Similarity S")
    ax.set_title(f"{tid} — {'Mons Mouton' if tid=='L018' else 'Jezero' if tid=='M001' else 'Gale' if tid=='M002' else 'Copernicus'}")
fig.suptitle("Similarity × suitability decision plane (top-5 in orange; never fused into one score)", fontsize=10)
fig.savefig(VIZ / "decision_plane_flagships.png", dpi=140)
plt.close(fig)

# ---------- Fig 3: ablation + robustness ----------
abl = pd.read_csv(RUNS / "ablation_study.csv")
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)
m = abl.groupby("ablation")["tau_vs_full"].mean().sort_values()
axes[0].barh(m.index, m.values, color="#4878a8")
axes[0].set_xlabel("mean Kendall tau vs full configuration")
axes[0].set_title("Ablations (flagship targets)")
for i, v in enumerate(m.values):
    axes[0].text(v + 0.005, i, f"{v:.3f}", va="center", fontsize=7)
noise = pd.read_csv(RUNS / "robustness_noise.csv")
blank = pd.read_csv(RUNS / "robustness_blanking.csv")
levels = ["2", "5", "10"]
axes[1].plot(levels, [noise[noise.perturbation == f"noise_{l}pct"]["tau"].mean() for l in levels],
             "o-", label="feature noise", color="#4878a8")
axes[1].plot(["10", "30"], [blank[blank.perturbation == f"blank_{l}pct"]["tau"].mean() for l in ["10", "30"]],
             "s--", label="feature blanking", color="#c96a4a")
axes[1].set_xlabel("perturbation level (%)"); axes[1].set_ylabel("mean Kendall tau vs baseline")
axes[1].set_title("Robustness suite"); axes[1].legend(fontsize=8); axes[1].grid(alpha=0.3)
fig.savefig(VIZ / "ablation_robustness.png", dpi=140)
plt.close(fig)

# ---------- Fig 4: ground-truth reference recovery ----------
gt = pd.read_csv(RUNS / "ground_truth_reference_recovery.csv")
fig, ax = plt.subplots(figsize=(9.5, 4.6), constrained_layout=True)
labels = [p.replace("_", " ") for p in gt["pair"]]
colors_gt = ["#2a9d8f" if r <= 5 else "#e9c46a" if r <= 10 else "#e76f51" for r in gt["meridian_rank"]]
ax.barh(range(len(gt)), gt["meridian_rank"], color=colors_gt)
ax.axvline(5, color="#888", ls="--", lw=0.8); ax.axvline(10, color="#bbb", ls=":", lw=0.8)
ax.set_yticks(range(len(gt))); ax.set_yticklabels(labels, fontsize=7.5)
ax.invert_yaxis()
ax.set_xlabel("MERIDIAN rank (of 60 Earth candidates)")
ax.set_title("Published/reference analog recovery (green ≤5, yellow ≤10)")
for i, r in enumerate(gt["meridian_rank"]):
    ax.text(r + 0.3, i, str(r), va="center", fontsize=7)
fig.savefig(VIZ / "ground_truth_recovery.png", dpi=140)
plt.close(fig)

# ---------- Fig 5: uncertainty posterior for L018 ----------
unc = pd.read_csv(RUNS / "uncertainty_flagships.csv")
u18 = unc[unc["target"] == "L018"].nsmallest(8, "point_rank").sort_values("point_rank")
fig, ax = plt.subplots(figsize=(9, 4.2), constrained_layout=True)
y = np.arange(len(u18))
xlo = np.clip(u18["jk_mean_rank"] - u18["jk_ci90_low"], 0, None)
xhi = np.clip(u18["jk_ci90_high"] - u18["jk_mean_rank"], 0, None)
ax.errorbar(u18["jk_mean_rank"], y, xerr=[xlo, xhi],
            fmt="o", color="#4878a8", capsize=3)
for i, (_, r) in enumerate(u18.iterrows()):
    ax.annotate(f"P(rank1)={r['jk_p_rank1']:.2f}", (r["jk_mean_rank"], i), fontsize=7,
                xytext=(6, -3), textcoords="offset points")
ax.set_yticks(y); ax.set_yticklabels(u18["candidate"])
ax.invert_yaxis(); ax.set_xlabel("posterior mean rank (90% jackknife CI)")
ax.set_title("L018 Mons Mouton — delete-1 jackknife posterior (deterministic, byte-reproducible)")
fig.savefig(VIZ / "L018_posterior.png", dpi=140)
plt.close(fig)

print("figures written:", sorted(p.name for p in VIZ.rglob('*.png')))
