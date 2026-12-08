# Public data intake registry — preliminary, 2026-12-06
No dataset downloaded or redistributed; no connector implemented. Dataset and service terms must be rechecked at acquisition. Keep raw source, retrieval UTC, query, licence version, attribution, digest, units, timezone, temporal/spatial resolution, gaps, QC, transformations and original vs derived status.

| Source / official reference | Preliminary finding | Intended role / remaining gate |
|---|---|---|
| Statistics Iceland https://statice.is/publications/open-data-access/ | CC BY 4.0, attribution; PxWeb API | Aggregate energy context; inspect specific tables, frequency, revisions, units; not hourly plant loads |
| ERA5 https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries | Hourly global reanalysis, 1940 onward, CC-BY indicated; single-level family 0.25 degrees (https://confluence.ecmwf.int/spaces/CKB/pages/726487526) | Temperature and weather scenarios; check dataset citation, latency, station comparison, point extraction and CDS account/API workflow. Reanalysis is not measured plant or local station data. |
| Icelandic Meteorological Office https://api.vedur.is/weather/ and https://www.ckan.island.is/is/dataset/vedur | Observation API; catalogue indicates Open Data Commons Attribution License | Station weather; confirm per-station/provider terms, cadence, QC, missing stations, limits and redistribution before activation |
| Open-Meteo https://open-meteo.com/en/license and https://open-meteo.com/en/pricing | Data CC BY 4.0; hosted free service restricted to non-commercial usage | Optional exploration; commercial use requires appropriate service arrangement or permitted self-hosting (separate AGPL terms). No reliance for offline use. |
| Orkustofnun https://orkustofnun.is/en/natural_resources/district_heating | Authority describes district heating data collection and dissemination | Candidate energy context; specific datasets/licences/cadence and access not qualified; no redistribution |

Future review: Eurostat energy, Icelandic geospatial data and Nordic equivalents, exact dataset terms and endpoints not yet verified. No hidden defaults from country aggregate statistics. Consultant-supplied metering and synthetic fixtures remain the core offline pathway.
