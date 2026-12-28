# AI-Enabled Healthcare Digital Twins: Five Case-Study Prototypes

> **Anonymised repository for double-blind peer review.** Author names, affiliations and links that could identify the authors have been removed. Project reports and presentations are omitted for the same reason.

[![License: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)

This repository contains the source code of the five digital twin prototypes analysed in, and the interactive assessment dashboard developed for:

> *A Multicriteria Assessment Framework for AI-Enabled Healthcare Digital Twins: Evidence from Prototypes and Published Models.* Manuscript submitted to *Digital Twin* (Taylor & Francis).

The paper uses these prototypes as a multiple-case study, from which it derives a multicriteria assessment framework for healthcare digital twins. The framework is implemented as an interactive dashboard in `assessment-dashboard/`.

**Online dashboard:** link withheld for double-blind review; the dashboard can be run locally (see below).

> **Not for clinical use.** All software in this repository was developed by students for research and education in a graduate course on AI for health. It has not been clinically validated, must not be used to make decisions about real patients, and does not provide medical advice.

---

## Contents

- [Repository structure](#repository-structure)
- [The five prototypes](#the-five-prototypes)
- [Running a prototype](#running-a-prototype)
- [Data](#data)
- [Tests and continuous integration](#tests-and-continuous-integration)
- [Reproducing the paper](#reproducing-the-paper)
- [Assessment dashboard](#assessment-dashboard)
- [How to cite](#how-to-cite)
- [License](#license)

---

## Repository structure

```
.
├── README.md                     this file
├── LICENSE                       MIT licence for the code
├── DATA_NOTICE.md                third-party data included in this repository
├── .github/workflows/ci.yml      runs the test suites of C1, C2, C4 and the dashboard
├── .streamlit/config.toml        dashboard theme (read by Streamlit Community Cloud)
├── C1-diabetes-twin/             Personalized Diabetes Monitoring Twin (DiabetesTwin-AI)
├── C2-cancer twin/               A lung cancer patient twin
├── C3-cardiac-twin/              Virtual Cardiac Patient Digital Twin
├── C4-hospital-twin/             Hospital Digital Twin Simulation Dashboard
├── C5-emergency-response-twin/   Emergency Response Twin (coupled patient–hospital)
└── assessment-dashboard/         Streamlit dashboard for the assessment framework
```

Each folder is the team's original project, unchanged, with its own README, dependency files, licence and documentation. The cases were developed independently and use different Python versions and dependencies, so **use a separate virtual environment for each one**. The C3 and C4 READMEs are written in French.

---

## The five prototypes

| Case | Domain | Twin level | Simulation core | Role of machine learning | Data |
|---|---|---|---|---|---|
| **C1** Diabetes Monitoring Twin | Glucose monitoring and forecasting | Patient | Rule-based 24-hour glucose simulator (meals, activity, stress, sleep) | Random Forest and HistGradientBoosting forecast glucose 30 minutes ahead | Real (PhysioNet CGMacros) and synthetic |
| **C2** Cancer Twin | Lung cancer | Patient | Gompertz tumour growth with therapy kill, acquired chemotherapy resistance and linear-quadratic radiotherapy | Estimates patient-specific parameters; particle-filter data assimilation | Real (TCIA NSCLC-Radiomics) and synthetic |
| **C3** Cardiac Twin | Intraoperative arrhythmia | Patient | Aliev–Panfilov two-variable cardiac excitation model driven by real beat timing | Gradient-boosting classifier separates normal rhythm from atrial fibrillation | Real (VitalDB Arrhythmia Database) |
| **C4** Hospital Twin | Hospital operations | System | Discrete-event simulation (SimPy) of arrivals, routing, length of stay and overflow | Occupancy forecasting, surge detection, staff-allocation optimisation | Synthetic |
| **C5** Emergency Response Twin | Pre-hospital cardiac emergencies | Coupled patient–hospital | Rule-based patient progression coupled to a three-hospital capacity model | 1D CNN with clinical rules classifies six ECG rhythm classes; risk forecast drives hospital allocation | Synthetic |

**C1 – Personalized Diabetes Monitoring Twin.** Streamlit app and FastAPI service with what-if lifestyle scenarios, 30-minute glucose forecasts and real-data evaluation with patient-level holdout. Synthetic trajectories can be exported as FHIR R5 Observations.

**C2 – Cancer Twin.** A probabilistic patient twin that recalibrates as new scans arrive, forecasts tumour trajectories with 90% intervals and simulates alternative treatment strategies. It has a FastAPI service and a Three.js browser demo.

**C3 – Virtual Cardiac Patient Digital Twin.** A six-layer architecture (data acquisition, signal processing, twin core, scenario engine, API, 3D visualisation) with nine what-if scenarios. The 3D viewers in `visualizations/` open directly in a browser.

**C4 – Hospital Digital Twin.** Real-time simulation of bed occupancy across four departments (66 beds), with forecasting, surge alerts and staff allocation, streamed to a web dashboard over WebSocket.

**C5 – Emergency Response Twin.** An ambulance ECG stream drives a patient twin whose risk forecast triggers bed and cath-lab reservation or diversion across three simulated hospitals. A React Three Fiber interface shows the ambulance and the hospital command floor.

---

## Running a prototype

Clone the repository once:

```bash
# download this anonymised repository as a ZIP and extract it, then:
cd <extracted-folder>
```

Then follow the commands for the case you want. Full instructions are in each folder's README.

| Case | Python | Commands (run from the repository root) |
|---|---|---|
| C1 | 3.12 | `cd C1-diabetes-twin && python -m venv .venv && source .venv/bin/activate && pip install -e ".[full,dev]" && streamlit run app.py` |
| C2 | 3.10–3.12 | `cd C2-cancer twin && python -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]" && make serve` (or open `index.html` for the browser demo) |
| C3 | 3.x (not pinned) | `cd C3-cardiac-twin/code && pip install "uvicorn[standard]" fastapi pandas numpy neurokit2 scikit-learn joblib && uvicorn api:app --port 8000`, then open `../visualizations/cardiac_twin_3d_stream.html` |
| C4 | 3.11 | `cd C4-hospital-twin && docker compose up --build`, or without Docker: `cd C4-hospital-twin/backend && pip install -r requirements.txt && uvicorn app.main:app --port 8000` |
| C5 | 3.11+ | `cd C5-emergency-response-twin && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && ./scripts/dev.sh` |

On Windows, activate the environment with `.venv\Scripts\activate`. Some case READMEs refer to their original folder names (for example `hospital-digital-twin` in C4); use the folder names above instead.

---

## Data

No complete clinical dataset is redistributed here. Two cases include small third-party data files under their original licences, as listed in [DATA_NOTICE.md](DATA_NOTICE.md). The MIT licence covers the code only, not these data.

| Case | Dataset | Source | Included here |
|---|---|---|---|
| C1 | CGMacros v1.0.0 | PhysioNet, https://doi.org/10.13026/3z8q-x658 | Small derived demo subset (CC BY-NC-SA 4.0); the full dataset is downloaded by `scripts/download_cgmacros.py` |
| C2 | NSCLC-Radiomics | The Cancer Imaging Archive (TCIA) | No patient data; see the C2 README for download steps |
| C3 | VitalDB Arrhythmia Database v1.0.0 | PhysioNet, https://doi.org/10.13026/axd6-wm13 | Derived rhythm features and two short ECG excerpts; raw waveforms are fetched with `code/fetch_real_ecg.py` |
| C4 | — | Synthetic, generated at run time | — |
| C5 | — | Synthetic, generated by the code | Trained CNN weights (`models/ecg_cnn.pt`) |

---

## Tests and continuous integration

The workflow in `.github/workflows/ci.yml` runs the existing test suites of the three cases that have one, and the dashboard tests, on every push and pull request:

| Case | Python | Tests |
|---|---|---|
| C1 | 3.12 | 10 |
| C2 | 3.11 | 20 |
| C4 | 3.11 | 8 |
| Dashboard | 3.12 | 29 |

C3 and C5 have no automated test suite. C5 includes a scenario evaluation script (`backend/evaluate.py`). The CI workflows inside the case folders are kept for reference but do not run, because GitHub only runs workflows from the repository root.

---

## Reproducing the paper

This anonymised copy corresponds to the version assessed in the manuscript. A permanent archived version with a DOI will be provided after review.

- **Case descriptions (Section 3 of the paper):** each case folder and its README.
- **Framework codings of C1–C5 and P1–P5:** stored in `assessment-dashboard/framework_data.json`. Load any case in the dashboard sidebar, or upload its JSON file, to reproduce its profile.

---

## Assessment dashboard

The dashboard in `assessment-dashboard/` implements the multicriteria assessment framework from the paper. Users describe their twin (Tao's five dimensions, twin level, connection to the real world), mark the evidence for 22 testing checks (tiers T1–T5) and 13 trust checks (validity, reliability, ethics), and get a live profile with the integration maturity, tier results and trust scores. An optional large language model explains the scores and suggests next steps.

Twins can also be described in a **JSON file and uploaded** in the sidebar, and every assessment can be saved as JSON and reloaded later. The format, a blank template and examples are documented in [`assessment-dashboard/README.md`](assessment-dashboard/README.md). The ten twins coded in the paper are included as worked examples.

**Run locally** (from the repository root):

```bash
cd assessment-dashboard
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The dashboard works without an API key, using built-in rule-based guidance. To use an LLM, copy `.env.example` to `.env` and add a `GROQ_API_KEY` (or a Gemini or OpenAI-compatible key).

The dashboard is a research and educational tool. It assesses how a twin is built and tested; it does not establish clinical validity.

---

## License

The code is released under the [MIT License](LICENSE). Each case folder also keeps its original MIT licence file.

Third-party data included in the repository are **not** covered by the MIT licence; they remain under their providers' terms (see [DATA_NOTICE.md](DATA_NOTICE.md)).

