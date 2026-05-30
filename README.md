# psgc-aux-data-repository

Supplementary PSGC (Philippine Standard Geographic Code) data extracted from official PSA (Philippine Statistics Authority) Publication Datafile releases.

The [barangay package](https://github.com/juanchivp/barangay) parses only core fields (`psgc_id`, `name`, `geographic_level`) from PSGC releases. This repository extracts the **auxiliary data** that PSA includes but the barangay package ignores.

## Data Fields

| Field | Description |
|---|---|
| `psgc_id` | 10-digit zero-padded PSGC identifier (key) |
| `correspondence_code` | Legacy/old PSGC code |
| `old_names` | Previous names for renamed areas |
| `city_class` | City classification: HUC, ICC, CC |
| `income_classification` | Municipal income class: 1st–6th class |
| `urban_rural` | Urban (`"U"`) or Rural (`"R"`) classification |
| `population` | Census population count (int) |
| `status` | Special status: Capital, Pob. (poblacion) |

## Output Structure

```
psgc-aux-data-repository/
    2021-08-19/
        psgc-aux-data.json
        psgc-aux-data.csv
    2022-04-29/
        psgc-aux-data.json
        psgc-aux-data.csv
    ...
    manifest.yaml
```

Each release directory contains a JSON file (list of objects keyed by `psgc_id`) and a CSV file with the same columns.

## Plugin Manifest

`manifest.yaml` at the repo root enables use as a **remote plugin** with the barangay package's plugin loader. Add the manifest URL to your `plugins.yaml` to fetch data at:
```
https://raw.githubusercontent.com/{repo}/{date}/psgc-aux-data.json
```

## Using the Parser

### Install

```sh
pip install psgc-aux-data-repository
```

Or with [uv](https://docs.astral.sh/uv/):
```sh
uv pip install psgc-aux-data-repository
```

### CLI

The CLI is available as `psgc-aux-data` (or `python -m psgc_aux_data_repository`).

**Parse a single release:**
```sh
psgc-aux-data parse -i ~/downloads/2025-04-23 -o .
```

**Parse all releases from a directory:**
```sh
psgc-aux-data parse -i ~/downloads/psgc-releases --all -o .
```

This scans `~/downloads/psgc-releases/` for subdirectories containing Publication Datafile xlsx files and outputs one directory per release.

### Programmatic API

```python
from psgc_aux_data_repository.parser import parse_release, parse_all
from pathlib import Path

# Single release
records = parse_release(Path("~/downloads/2025-04-23"))

# All releases in a directory
dates = parse_all(Path("~/downloads/psgc-releases"), Path("./output"))
```

## Expected Input Structure

The parser expects PSA Publication Datafile `.xlsx` files with a sheet named **`PSGC`**.

**For `--all` mode**, the input directory should contain subdirectories named by release date (e.g. `2025-04-23/`), each with a Datafile xlsx:
```
psgc-releases/
    2021-08-19/
        PSGC-2Q-2021-Publication-Datafile-01092021.xlsx
        PSGC20202220Summary.xlsx       # ignored
        Press-Release.pdf               # ignored
    2025-04-23/
        PSGC-1Q-2025-Publication-Datafile.xlsx
        ...
```

The parser automatically finds the xlsx file with **`Datafile`** in its filename within each subdirectory. Other files (summaries, PDFs, changes) are ignored. Empty directories are skipped.

**For single-release mode**, the input path points directly to a release directory containing the Datafile xlsx.

### Column Handling

The parser handles column naming variations across releases:

- **PSGC ID**: matches `10-digit PSGC` or `Code` (2021 release); zero-pads to 10 digits
- **Correspondence Code**: exact match on `Correspondence Code`
- **Income Classification**: fuzzy match on `Income` + `Classification` (handles `Income\nClassification` with newline, or `Income\nClassification (DOF DO No. 074.2024)`)
- **Urban/Rural**: fuzzy match on `Urban` or `Rural`
- **Population**: regex match on `<year> Population`; picks the latest census year when multiple columns exist (e.g. `2015 Population` and `2020 Population`)
- **Status**: exact match on `Status`

## Development

```sh
git clone https://github.com/<user>/psgc-aux-data-repository.git
cd psgc-aux-data-repository
uv sync
```

### Source Data

Download PSA Publication Datafiles from the [PSA website](https://psa.gov.ph/classification-philippine-standard-geographic-code-psgc) and place them in release-date subdirectories.

### Run the Parser

```sh
python -m psgc_aux_data_repository parse -i ~/path/to/releases --all -o .
```
