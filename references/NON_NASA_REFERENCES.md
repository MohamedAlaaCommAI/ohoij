# Non-NASA and External Data Sources

Verified external (non-NASA) sources used by AnalogAtlas: ESA/Copernicus, JAXA/DARTS, USGS
Astrogeology, Microsoft Planetary Computer (as an acquisition platform), and the project's
own competition data-release workspace. NASA-origin sources are documented separately in
[NASA_REFERENCES.md](NASA_REFERENCES.md).

**Verification legend**

- **Verified** — the URL returned HTTP 200 from the build environment on 2026-11-14.
- **Portal verified** — portal/domain confirmed via search or the hosting registry page;
  automated direct fetch was blocked (HTTP 403/000) from the build environment.

> Classification rule applied throughout: the **original data producer** is distinguished
> from the **platform hosting or distributing** the data. A dataset produced by ESA but
> accessed through Microsoft Planetary Computer is described as ESA-produced and
> Microsoft-hosted — never as a Microsoft scientific dataset. USGS is a separate
> institution from NASA.

| # | Organization | Dataset | Role | Reference URL | Domain | Repository files | Licence / attribution | Verification |
|---|---|---|---|---|---|---|---|---|
| 1 | ESA (Copernicus programme) | Copernicus DEM GLO-30 (30 m global DSM) | **Original data producer** | [Planetary Computer dataset page](https://planetarycomputer.microsoft.com/dataset/cop-dem-glo-30) · [Copernicus programme](https://www.copernicus.eu/) | planetarycomputer.microsoft.com; copernicus.eu | All 60 baseline Earth-site features (`catalogs_01_Earth_Terrain_Catalog.csv`); 469 expanded Earth windows; Stage-7 screening provider (`meridian/meridian/screening.py`) | Free use with attribution (Copernicus DEM licence); Planetary Computer distribution terms | Verified |
| 2 | Microsoft Planetary Computer | STAC API + SAS-token COG access for `cop-dem-glo-30` | **Distributor / acquisition platform** (not the producer) | [Planetary Computer STAC API](https://planetarycomputer.microsoft.com/api/stac/v1/) | planetarycomputer.microsoft.com | `meridian/meridian/screening.py` (Stage-7 beyond-pool search); documented in HOW_TO_RUN | Provider distribution terms; no credentials required (SAS tokens) | Verified |
| 3 | JAXA (SELENE/Kaguya) | Kaguya Multiband Imager level-5 map products (FeO wt%, mineral percentages) | **Original data producer** | [DARTS dataset `darts:sln-l-mi-5-map-v3.0`](https://darts.isas.jaxa.jp/en/datasets/darts:sln-l-mi-5-map-v3.0) | darts.isas.jaxa.jp | `catalogs_04_Moon_Mineralogy_Catalog.csv`; `ground_truth_gt1_feo_table.csv`; C5 maficity ranks (Moon side) | JAXA DARTS terms of use (open scientific use with attribution) | Verified |
| 4 | JAXA (SELENE Terrain Camera) | SLDEM2015 lunar DEM (joint with NASA LOLA) | **Co-producer** (NASA LRO LOLA co-produces; listed in NASA_REFERENCES too) | [DARTS](https://darts.isas.jaxa.jp/) · [PDS Imaging Node](https://pds-imaging.jpl.nasa.gov/data/lro/) | darts.isas.jaxa.jp; pds-imaging.jpl.nasa.gov | `catalogs_02_Moon_Terrain_Catalog.csv` + corrected stats | JAXA DARTS terms + NASA PDS (public domain) | Portal verified |
| 5 | USGS Astrogeology Science Center | Geologic Map of Mars (Tanaka et al. 2014); Unified Geologic Map of the Moon (Fortezzo et al. 2020) | **Original data producer** | [Geologic Map of Mars GIS](https://astrogeology.usgs.gov/search/map/Mars/Geology/Mars_Geologic_Map_GIS_v1) · [Unified Geologic Map of the Moon](https://astrogeology.usgs.gov/search/map/Moon/Geology/Unified_Geologic_Map_of_the_Moon_GIS_v2) | astrogeology.usgs.gov | `catalogs_05_Mars_Geology_Catalog.csv` (map-unit ages; Moon map supports the same layer family) | USGS public-domain data policy | Verified |
| 6 | USGS Astrogeology Science Center (host); S.J. Robbins et al. (producer) | Moon Crater Database v1 Robbins (craters ≥ 1–2 km); Mars crater catalog (Robbins & Hynek 2012) | **Producer: individual researchers; host: USGS** | [Moon Crater Database v1 Robbins](https://astrogeology.usgs.gov/search/map/moon_crater_database_v1_robbins) · Mars catalog paper [DOI 10.1029/2011JE003966](https://doi.org/10.1029/2011JE003966) | astrogeology.usgs.gov; doi.org | `catalogs_06_Crater_Density_Catalog.csv` (per-site summaries) | USGS public-domain data policy (lunar DB); Mars catalog per publication terms | Verified (lunar); Portal verified (Mars paper DOI resolves, publisher page bot-blocked) |
| 7 | USGS Astrogeology Science Center | `astrogeo-ard` S3 bucket + [STAC catalog](https://stac.astrogeology.usgs.gov) (LOLA + CTX controlled DTM collections) | **Distributor / cloud host** for the NASA/USGS ARD collections | [USGS STAC](https://stac.astrogeology.usgs.gov) | stac.astrogeology.usgs.gov | Expanded-pool window metadata (`source_dataset_id` rows) | CC0 1.0 collections (verified on AWS registry pages) | Verified |
| 8 | USGS (EROS) | Landsat distribution via EarthExplorer | **Distributor** (Landsat is a joint NASA/USGS programme; NASA role in NASA_REFERENCES) | [EarthExplorer](https://earthexplorer.usgs.gov/) | earthexplorer.usgs.gov | `catalogs_08_Earth_Thermal_Catalog.csv` (underlying imagery) | USGS public-domain data policy | Verified |
| 9 | ESA (Copernicus Sentinel-2) | Sentinel-2 Level-2A surface reflectance (Earth spectral indices) | **Original data producer** | [Sentinel-2 mission page](https://sentinel.esa.int/web/sentinel/missions/sentinel-2) | sentinel.esa.int | `catalogs_07_Earth_Spectral_Indices_Catalog.csv` (Earth-side maficity proxy) | Copernicus open licence | Portal verified |
| 10 | AnalogAtlas team | `AnalogAtlas_New_Algorithm_Data_Release` Google Drive workspace (1,217 files) | **Competition data-release workspace** (team-owned; acquisition channel for the processed catalogs) | Identifiers shipped: [traceability_matrix.csv](../datasets/metadata/traceability_matrix.csv) · [Dataset_Catalog_drive_manifest.json](../datasets/metadata/Dataset_Catalog_drive_manifest.json) | drive.google.com | All `meridian/data/catalogs/*.csv` ( originals via Drive IDs); `datasets/release_bundles/`; acquisition scripts `pipelines/enumerate_drive.py`, `pipelines/download_*.py` | Team release; underlying data per upstream per-dataset terms above | Verified (inventory of 1,217 file IDs shipped; original raw files not redistributed) |

## Third-party-derived material in the expanded pool (honesty section)

Version 1.1 of the project ingested 469 Earth candidate windows and 12 high-resolution
planetary targets through a third-party processing package (an external data build that
shared the same GLO-30 source and window conventions). Per this repository's
data-provenance policy, that package is not cited by name in public-facing material.
Instead:

1. **Primary scientific providers are traced directly from the metadata** shipped inside
   the integration build (`meridian/data/expanded/expanded_window_metadata.csv`, column
   `source_dataset_id`): ESA Copernicus GLO-30 (469 Earth windows), NASA/USGS Barker LOLA
   south-polar DTMs (8 lunar targets), NASA/USGS MRO CTX controlled DTMs (4 Mars targets).
2. **Per-dataset licences were preserved** (rows above): the NASA/USGS collections are CC0
   (verified), Copernicus GLO-30 is free-use-with-attribution, and the thermal context
   layer's NASA product IDs (`ECO_L2T_LSTE v002`, `VNP43MA3 v002`, `EMITL2BMIN v002`,
   `MGS-M-TES-5-TIMAP-V1.0`, `LRO-L-DLRE-5-PRP-V2.0`) are carried verbatim in the shipped
   `ti_source` column.
3. **Provenance of the derived rows is labeled as third-party-derived processing**: the
   integration performed definition-verified scalar mapping and a weighted 16-bin slope
   histogram rebin; the calibration evidence that this produced the same physical values as
   the baseline pipeline is shipped in `expanded_calibration_table.csv` (identical Death
   Valley window relief delta 0.02%).
4. No dataset in this repository is attributed to NASA, JAXA, ESA or USGS beyond what the
   shipped metadata supports.

## Honesty items

- `sentinel.esa.int` and JAXA's classic `darts.is.jaxa.jp` alias could not be fetched
  directly from the build environment (network-blocked); the verified DARTS dataset URL
  above is the current canonical entry point.
- The Tier-1 release workspace is the team's own shared Google Drive: its 1,217 file IDs
  are published for traceability, but access to the workspace itself is controlled by the
  team, and the original raw files are **not** redistributed in this repository.
- Robbins & Hynek (2012) Mars crater catalog: the USGS-hosted landing page for the Mars
  catalog could not be confirmed; the reference published here is the JGR-ESP paper DOI,
  which is the producer's authoritative citation.

See also: [NASA_REFERENCES.md](NASA_REFERENCES.md) · [DATA_PROVENANCE.csv](DATA_PROVENANCE.csv) ·
[documentation/data_provenance.md](../documentation/data_provenance.md).
