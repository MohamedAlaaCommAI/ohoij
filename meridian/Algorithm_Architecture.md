# MERIDIAN Architecture

```
Stage 0  Data foundation        meridian/data.py      — corpus loader (core+supplementary merge,
                                                        domain catalogs, ground truth), provenance
Stage 0  Comparability          meridian/taxonomy.py  — 6-class code-enforced taxonomy, κ admission
Stage 1  Channels               meridian/channels.py  — C1 regime, C2 profile, C3 whitened,
                                                        C4 distribution, C5 gated proxies
Stage 2-3 Fusion                meridian/fusion.py    — chance calibration (μ_c), measured
                                                        complementarity weights, reliability ρ,
                                                        three-valued missing semantics, S=100·e^(−D)
Stage 4  Uncertainty            meridian/uncertainty.py — jackknife posterior, Bayesian bootstrap,
                                                        feature-block stability
Stage 5  Agreement Navigator    meridian/consensus.py — 3 arms, Jaccard@10 agreement, weighted Borda
Stage 6  Decision plane         meridian/suitability.py — H index, quadrants, Pareto frontier
Stage 7  Global screening       meridian/screening.py — PC GLO-30 provider, 12-km extractor,
                                                        identical core schema, novel-site list
Stage 8  Explanation            meridian/engine.py    — per-pair channel shares, feature
                                                        contributions, similar/different lists
```
Every module maps to a documented weakness of the five audited algorithms (see
documentation/algorithm_description.md).
