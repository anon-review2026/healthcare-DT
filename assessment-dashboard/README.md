# Healthcare digital twin assessment

Streamlit dashboard for the healthcare digital twin multicriteria evaluation framework (§§4.1–4.2), with free LLM guidance (Groq):

1. **DT profile summary** — plain-language overview  
2. **Score explanations** — why each T1–T5 / V/R/E result is met, partly met, or not  
3. **Prioritized next steps** — 3–5 improvements with check IDs  

Each evidence check can be marked **Not met**, **Reported by developers**, or **Independently verified** (paper §4.2).

## Upload a twin description (JSON)

Instead of filling in the form by hand, you can describe a twin in a JSON file and upload it in the sidebar (**Upload a twin description**). The form is filled in and the evaluation appears straight away. You can then adjust any answer in the dashboard.

1. Click **Download blank template** in the sidebar, or start from a file in [`examples/`](examples/).
2. Fill in the twin, its connection to the real world, and the evidence for each check.
3. Upload the file. If something is wrong, the sidebar lists every problem found, with the field name.

**Format** (only `twin.name` is required; anything missing uses the dashboard default):

```json
{
  "schema": "dt-assessment",
  "schema_version": "1.0",
  "twin": {
    "name": "Example sepsis early-warning twin",
    "physical_entity": "ICU patient",
    "virtual_entity": "Rule-based deterioration model with an ML risk score",
    "twin_data": "Vital signs and lab values",
    "services": "Six-hour sepsis risk forecast",
    "level": "Patient"
  },
  "connection": {
    "direction": "in",
    "automation": "auto",
    "frequency": "Near real time",
    "entity_source": "real",
    "standards": true
  },
  "evidence": {
    "1a": "verified",
    "1b": "reported",
    "2a": "reported"
  }
}
```

| Field | Allowed values |
|---|---|
| `twin.level` | `Patient`, `System`, `Coupled` |
| `connection.direction` | `none`, `in`, `both` |
| `connection.automation` | `manual`, `auto` |
| `connection.frequency` | `Offline`, `Per event`, `Near real time` |
| `connection.entity_source` | `real`, `sim` |
| `connection.standards` | `true`, `false` |
| `evidence.<check id>` | `none`, `reported` (reported by the developers), `verified` (independently verified) |

Check ids are `1a`–`5d` for the evidence tiers and `V1`–`V4`, `R1`–`R4`, `E1`–`E5` for trust. The template lists every id with its description under `_reference`. Checks you leave out count as `none`, and keys starting with `_` are ignored. The labels shown in the dashboard (e.g. `"Both directions"`, `"Simulated"`) are also accepted.

A JSON Schema for validating files outside the dashboard is in [`schema/dt-assessment-1.0.schema.json`](schema/dt-assessment-1.0.schema.json).

**Saving and results.** Under the profile, **Save twin (JSON)** downloads the current assessment in the same format, so you can upload it later to continue. **Download evaluation results (JSON)** adds the integration maturity, tier statuses, trust scores and, if generated, the LLM guidance.

**Privacy.** Uploaded files are read in memory for your session only and are not stored by the dashboard. If you generate LLM guidance, the assessment is sent to the LLM backend you selected.

## Tests

```bash
pip install pytest
pytest
```

The tests check that all ten coded cases survive a save-and-upload round trip with identical results, that the example files load, and that invalid files give clear error messages.

## Local run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add GROQ_API_KEY
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push this repo to GitHub.
2. Open [share.streamlit.io](https://share.streamlit.io) → **New app**.
3. Settings:
   - **Repository:** this repo  
   - **Branch:** `main`  
   - **Main file path:** `assessment-dashboard/app.py` (or `app.py` if deployed from the standalone dashboard repository)
4. **Secrets:**

```toml
GROQ_API_KEY = "gsk_..."
```

5. Deploy.
