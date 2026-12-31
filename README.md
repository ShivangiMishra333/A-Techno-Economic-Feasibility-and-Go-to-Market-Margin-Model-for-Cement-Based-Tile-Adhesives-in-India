# Included project data

This repository includes two reviewed, read-only project data files so the application and its workbook-dependent tests run from a fresh clone:

- `source_workbook.xlsx`: the project's nine-sheet techno-economic model. It contains public-source price references, indicative formulations and clearly stated modelling assumptions. It is not Tejas internal data or an approved production recipe.
- `supplier_intelligence_snapshot_READ_ONLY.db`: a snapshot containing 23 public-listing records across five material categories and eight evaluation factors. It contains no supplier-lead contact records. Five listings were page-rechecked and 18 remain unverified. None is represented as a supplier-confirmed quotation.

The dashboard reads the source workbook and supplier snapshot without modifying them. User-created recipes, scorecards and quotation drafts are stored in separate local SQLite files and are excluded from version control.

## Important limitations

- Public listing prices are indicative and can change. Verify directly with suppliers before procurement.
- Missing freight, tax, MOQ, stock, lead-time and quality information remains missing. The system must not infer it.
- Formulations are indicative model inputs, not manufacturer-approved production recipes.
- Financial outputs depend on the workbook's assumptions and source-data quality.
- Do not add private supplier contacts, confidential quotations, credentials or company-internal assumptions to this repository.
