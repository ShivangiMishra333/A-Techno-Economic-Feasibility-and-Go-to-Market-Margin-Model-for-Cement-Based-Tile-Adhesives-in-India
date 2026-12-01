# Next Development Steps: Excel Model to Python Application

## Phase 1: Audit the Excel model

- Map every input, formula and output.
- Identify hard-coded assumptions and formula dependencies.
- Recalculate the workbook in a spreadsheet engine.
- Create test cases for unit conversion, recipe totals, factory cost, landed cost and channel comparison.
- Reconcile Python outputs against the Excel workbook before building the interface.

## Phase 2: Improve the supplier data workflow

- Define a standard supplier record: material, supplier, location, product grade, price, unit, pack size, MOQ, GST/tax basis, freight basis, payment terms, source URL, date collected and verification status.
- Distinguish public listing prices from supplier-confirmed quotations.
- Add CSV/Excel import and manual entry.
- Investigate permitted APIs or other authorised data access before automating any marketplace collection.
- Do not bypass logins, CAPTCHAs, access restrictions or platform terms.

## Phase 3: Build the Python calculation engine

- Standardise units and convert supplier prices to comparable units.
- Calculate material cost per bag from the selected recipe.
- Calculate factory cost and landed cost by delivery lane.
- Calculate contribution and channel comparisons from explicit assumptions.
- Run low/base/high and user-defined sensitivity scenarios.
- Add validation checks and clear warnings for missing or unverified inputs.

## Phase 4: Build the Streamlit application

Planned pages:

1. Overview and model status.
2. Supplier comparison.
3. Cost build-up per bag.
4. Delivery lane and landed-cost comparison.
5. Sensitivity analysis.
6. Dealer-versus-direct economics.
7. Data quality and validation log.

## Phase 5: Test and document

- Compare Python results with Excel calculations.
- Test boundary cases and missing data.
- Record known limitations.
- Add screenshots and a short demo.
- Publish only non-confidential data and evidence.

## Definition of done

The application is ready for portfolio demonstration when another person can load the sample input file, change assumptions, reproduce the calculations, understand which data is verified versus assumed, and inspect the limitations.
