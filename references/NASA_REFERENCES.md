# NASA Data Sources

Verified NASA-origin and NASA-operated data sources used by AnalogAtlas. These are the
sources the Space Apps competition recognizes as NASA data. Every entry states the exact
repository files that depend on it, the retrieval channel, and the verification status.

**Verification legend**

- **Verified** — the URL returned HTTP 200 from the build environment on 2026-11-14 (or is
  the included repository file itself).
- **Portal verified** — the institutional portal/domain is confirmed (via web search or the
  hosting registry page); automated direct fetch of the exact file-level URL was blocked
  (HTTP 403/000) from the build environment, so only the portal-level URL is published.

> Classification rule applied throughout: the **original data producer** is distinguished
> from the **platform hosting or distributing** the data. USGS Astrogeology is a separate
> institution from NASA even where it distributes NASA-mission derived products; those
> products appear here only when the NASA mission/production role is documented, and the
> distribution role is stated separately.

| # | Dataset / product | NASA organization / mission | Repository files that depend on it | Original data included? | Reference URL | Domain | Retrieval | Processing script | Licence / terms | Verification |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | MOLA MEGDR 463 m global mosaic (Mars terrain) | NASA Mars Global Surveyor — MOLA instrument team (JPL/GSFC) | `meridian/data/catalogs/catalogs_03_Mars_Terrain_Catalog.csv`; every Mars-target feature in `core_feature_matrix.csv` | No (global raster; per-site features included) | [PDS Imaging Node — MGS volumes](https://pds-imaging.jpl.nasa.gov/data/mgs/) | pds-imaging.jpl.nasa.gov | Download (PDS) | Tier-1 harmonization; bands < 926 m excluded pairwise (κ=2) | NASA PDS (public domain) | Portal verified |
| 2 | MRO CTX controlled Digital Terrain Models (~20 m; 4 expanded-pool Mars targets) | NASA Mars Reconnaissance Orbiter — CTX; DTM production NASA/USGS joint | `meridian/data/expanded/expanded_window_metadata.csv` (rows `usgs-ard-mro-ctx-controlled-dtm`); features in `expanded_corpus.csv` | No (rasters; per-window derived features included) | [NASA/USGS Controlled MRO CTX DTMs — AWS Open Data](https://registry.opendata.aws/nasa-usgs-controlled-mro-ctx-dtms/) | registry.opendata.aws (S3 `astrogeo-ard`; STAC `stac.astrogeology.usgs.gov`) | STAC / anonymous S3 | Expanded-pool integration (definition-verified scalars + 16-bin slope histogram) | CC0 1.0 (verified on the registry page) | Verified |
| 3 | LRO LOLA products (SLDEM2015 component; illumination/PSR products; 5 m south-polar DEM models by Barker et al. 2020) | NASA Lunar Reconnaissance Orbiter — LOLA | `meridian/data/catalogs/catalogs_02_Moon_Terrain_Catalog.csv` + `catalogs_moon_terrain_stats_corrected.csv`; `catalogs_09_Moon_Ice_Favorability_Catalog.csv`; 8 expanded-pool lunar targets (`usgs-ard-barker-lola-south-pole-dtm`) | No (global products; per-site features + window metadata included) | [PDS Imaging Node — LRO volumes](https://pds-imaging.jpl.nasa.gov/data/lro/) · [NASA/USGS LOLA COG collection](https://registry.opendata.aws/nasa-usgs-lunar-orbiter-laser-altimeter/) | pds-imaging.jpl.nasa.gov; registry.opendata.aws | Download / STAC / anonymous S3 | Tier-1 harmonization (bands < 474 m excluded); expanded-pool integration | NASA PDS (public domain); astrogeo-ard collection CC0 1.0 (verified) | Portal verified (PDS); Verified (AWS registry) |
| 4 | Diviner Lunar Radiometer PRP (ice-favorability input) | NASA LRO — Diviner instrument | `meridian/data/catalogs/catalogs_09_Moon_Ice_Favorability_Catalog.csv`; `meridian/data/expanded/expanded_environment_context.csv` (`ti_source`: `LRO-L-DLRE-5-PRP-V2.0`) | No (product IDs recorded per row) | [PDS Imaging Node — LRO volumes](https://pds-imaging.jpl.nasa.gov/data/lro/) (Diviner radiance products, PDS Geosciences Node) | pds-imaging.jpl.nasa.gov | Download (PDS) | Tier-1 processing (PSR proximity + illumination favorability) | NASA PDS (public domain) | Portal verified |
| 5 | Landsat Collection-2 surface temperature (Earth thermal context) | Joint NASA/USGS programme — NASA builds/launches the sensors; USGS operates and distributes | `meridian/data/catalogs/catalogs_08_Earth_Thermal_Catalog.csv` | No | [USGS EarthExplorer](https://earthexplorer.usgs.gov/) | earthexplorer.usgs.gov | Download / API | Tier-1 processing (site-level LST summaries) | USGS public-domain data policy (Landsat free and open) | Verified |
| 6 | ECOSTRESS LSTE (`ECO_L2T_LSTE` v002) — expanded-pool thermal context | NASA JPL ECOSTRESS instrument on the ISS; distributed by NASA LP DAAC | `meridian/data/expanded/expanded_environment_context.csv` (558 rows list `ECO_L2T_LSTE v002` in `ti_source`) | No (per-window thermal-inertia context values included) | [NASA LP DAAC](https://lpdaac.usgs.gov/) | lpdaac.usgs.gov | Download / API | Expanded-pool integration (apparent thermal inertia) | NASA open-data guidance (LP DAAC products public domain) | Portal verified |
| 7 | VIIRS surface albedo (`VNP43MA3` v002) — expanded-pool context | NASA Suomi NPP/NOAA-20 VIIRS (NASA LP DAAC distribution) | `meridian/data/expanded/expanded_environment_context.csv` (`ti_source`: `VNP43MA3 v002`) | No | [NASA LP DAAC](https://lpdaac.usgs.gov/) | lpdaac.usgs.gov | Download / API | Expanded-pool integration | NASA open-data guidance (public domain) | Portal verified |
| 8 | EMIT L2B mineralogy (`EMITL2BMIN` v002) — expanded-pool context only | NASA JPL EMIT mission (Earth Surface Mineral Dust Source Investigation); LP DAAC distribution | `meridian/data/expanded/expanded_environment_context.csv` (`ti_source`: `EMITL2BMIN v002`) | No | [NASA LP DAAC](https://lpdaac.usgs.gov/) | lpdaac.usgs.gov | Download / API | Expanded-pool integration — **excluded from C5**: EMIT classes not calibrated to Kaguya maficity ranks (documented exclusion) | NASA open-data guidance (public domain) | Portal verified |
| 9 | MGS TES thermal inertia map (`MGS-M-TES-5-TIMAP-V1.0`) — expanded-pool Mars context | NASA Mars Global Surveyor — TES instrument (PDS) | `meridian/data/expanded/expanded_environment_context.csv` (`ti_source`: `tes:MGS-M-TES-5-TIMAP-V1.0 global_ti_night_2007`) | No | [NASA PDS Geosciences Node](https://pds-geosciences.wustl.edu/) | pds-geosciences.wustl.edu | Download (PDS) | Expanded-pool integration | NASA PDS (public domain) | Portal verified |
| 10 | SLDEM2015 (JAXA/NASA joint lunar DEM) | NASA LRO LOLA + JAXA SELENE Terrain Camera joint product | `meridian/data/catalogs/catalogs_02_Moon_Terrain_Catalog.csv` + `catalogs_moon_terrain_stats_corrected.csv` | No | [PDS Imaging Node — LRO volumes](https://pds-imaging.jpl.nasa.gov/data/lro/) | pds-imaging.jpl.nasa.gov (also at JAXA DARTS) | Download | Tier-1 harmonization | NASA PDS + JAXA DARTS terms (open scientific use with attribution) | Portal verified |

## Notes and honesty items

- **MOLA MEGDR posting discipline.** Mars comparisons are bounded by the 463 m posting;
  wavelength bands below 926 m are excluded pairwise by the comparability taxonomy rather
  than silently resampled (κ=2 Nyquist-class admission).
- **Kaguya MI coverage cap.** Lunar mineralogy stops at ±50° latitude; that source is JAXA
  (see [NON_NASA_REFERENCES.md](NON_NASA_REFERENCES.md)) and is listed here only via the
  NASA-side LOLA/Diviner ice products.
- **Barker LOLA south-polar DTMs.** The source material cited DOI `10.5066/P13YV93V` for the
  Barker 5 m south-polar DEM series; that DOI did **not** resolve (HTTP 404) during this
  repository build and is therefore **not published** as a reference. The verified DOI
  `10.5066/P9V5JIWH` covers the NASA/USGS LOLA cloud-optimized point-cloud collection on the
  `astrogeo-ard` bucket — not the Barker DTM series specifically. The Barker series
  (Barker et al. 2020, *Icarus*, [S0032063320303329](https://www.sciencedirect.com/science/article/abs/pii/S0032063320303329))
  remains **portal verified** through PDS/ARD holdings; a file-level URL could not be
  independently confirmed from the build environment.
- **Landsat attribution.** Landsat is genuinely joint: NASA developed and launched the
  missions; USGS operates, processes and distributes the data. AnalogAtlas treats Landsat
  as NASA-origin with the USGS distribution role stated (not as USGS-only data).
- **Competition release workspace.** The team's own Google Drive workspace
  (`AnalogAtlas_New_Algorithm_Data_Release`, 1,217 inventoried files) is the **acquisition
  channel** for most processed catalogs — not a NASA source. It is documented in
  [DATA_PROVENANCE.csv](DATA_PROVENANCE.csv) rows D044/D045 and
  [NON_NASA_REFERENCES.md](NON_NASA_REFERENCES.md).

See also: [DATA_PROVENANCE.csv](DATA_PROVENANCE.csv) (full field-level catalog),
[NON_NASA_REFERENCES.md](NON_NASA_REFERENCES.md) (ESA / JAXA / USGS / other providers),
[documentation/data_provenance.md](../documentation/data_provenance.md) (the complete data flow).
