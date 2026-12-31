# Tile Adhesive Intelligence System

An industrial decision-support application for cement-based tile adhesive manufacturing economics, recipe analysis, supplier intelligence, quotation intake, procurement scenarios and financial sensitivity analysis.

## What the application covers

- Manufacturing cost and landed-cost modelling per 20 kg bag
- Recipe and product hierarchy analysis
- Supplier listing comparison and scorecards
- PDF quotation intake with human review
- Procurement and transportation scenarios
- Financial forecasting and Monte Carlo cost simulation
- Dark industrial interface with consistent Plotly visualisations

## Technology

Python, Streamlit, pandas, Plotly, SQLite, Excel/OpenPyXL, SciPy and pytest.

## Run locally

Python 3.10 or later is recommended.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app_dashboard.py
```

Open `http://localhost:8501`.

## Deploy a public demo

1. Create a public GitHub repository and push this project.
2. Sign in to Streamlit Community Cloud.
3. Select **Create app**, choose this repository, branch `main`, and `app_dashboard.py` as the entry point.
4. Deploy. No secrets or external API keys are required for the current application.

The app expects the included files `data/source_workbook.xlsx` and `data/supplier_intelligence_snapshot_READ_ONLY.db`. Streamlit Community Cloud receives these files through the public repository.

## Data provenance and limitations

The workbook uses public-source price references and stated assumptions. It is not Tejas internal data. The SQLite snapshot contains 23 public-listing records across five material categories. Five listings were page-rechecked and 18 remain unverified. No record is represented as a supplier-confirmed quotation.

The application does not claim that public listing prices are current supplier offers. Verify all commercial details directly before procurement. Missing freight, tax, MOQ, stock, lead-time and quality information remains missing. Indicative formulations are not manufacturer-approved production recipes. Contribution is not net profit.

See `data/README.md` for the data inventory and handling rules.

## Tests

```powershell
python -m pytest -q
```

The complete test suite includes workbook-dependent checks and should pass with the included data files. GitHub Actions runs the same suite on pushes and pull requests.

## Security and data handling

The source workbook and supplier snapshot are read-only. User-created recipes, scorecards and quotation drafts are stored in separate local SQLite files. Those files, `.env` files, Streamlit secrets, PDFs and other private data are ignored by Git.

Do not commit private supplier contacts, confidential quotations, credentials, customer data or company-internal assumptions.

## Project status

The repository contains the application source, tests and reviewed demo data. A successful CI run verifies automated tests, not live browser rendering. Deployment should be considered complete only after the hosted app loads and the main pages are checked.
