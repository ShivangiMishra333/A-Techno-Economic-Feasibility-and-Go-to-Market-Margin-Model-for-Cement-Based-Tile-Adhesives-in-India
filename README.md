# A Techno-Economic Feasibility and Go-to-Market Margin Model for Cement-Based Tile Adhesives in India

## 1. Project Overview

This project examines the techno-economic feasibility and go-to-market economics of cement-based tile adhesives in India.

The objective is to understand how raw material procurement, manufacturing expenses, supplier pricing, transportation and distribution decisions influence the final cost and profitability of a 20 kg tile adhesive bag.

The project starts with an Excel-based cost model and aims to develop into a Python-powered business decision-support application using Streamlit.

## 2. Business Problem

Manufacturing businesses need to understand more than the purchase price of raw materials.

They need to evaluate:
- Which suppliers offer competitive and technically suitable materials?
- What is the actual estimated cost of manufacturing one bag?
- How do transportation and logistics affect landed cost?
- How sensitive is profitability to raw material price changes?
- How should the product be priced?
- Is dealer distribution more economical than direct selling?

This project aims to bring these factors into one structured decision-making framework.

## 3. Project Objectives

1. Analyse raw material procurement costs.
2. Evaluate supplier prices and available specifications.
3. Estimate manufacturing cost per 20 kg bag.
4. Calculate landed cost across different logistics scenarios.
5. Analyse contribution margins and break-even points.
6. Compare dealer-led and direct distribution economics.
7. Perform sensitivity and scenario analysis.
8. Identify potential procurement and cost optimisation opportunities.
9. Develop a Python-based application to automate calculations and present business insights.

## 4. Current Deliverable: Excel Cost Model

The existing Excel model contains nine worksheets:

1. Read Me
2. Input Prices
3. Dealer Survey
4. Assumptions
5. Recipe
6. Cost Per Bag
7. Sensitivity
8. Margin vs Dealer
9. Formula Guide

The workbook includes:
- Supplier listing references and price conversions.
- Low, base and high cost scenarios.
- Indicative formulation options.
- Manufacturing cost calculations.
- Three illustrative delivery lanes.
- Cost sensitivity analysis.
- Dealer versus direct channel comparison.

## 5. Planned Technology Development

The next phase is to transform the existing Excel model into an interactive Python application.

### Technology Stack

- Python: Calculation engine and data processing.
- Streamlit: Interactive application interface.
- Pandas: Supplier data management and analysis.
- Excel/CSV: Input and data import.
- Visualisation libraries: Cost, margin and sensitivity charts.

### Planned Application Features

**A. Supplier Intelligence**
- Structured supplier database.
- Raw material price comparison.
- Supplier specifications and location.
- Price and quotation validation.
- CSV/Excel import.
- Automated data collection where permitted.

**B. Cost Modelling**
- Raw material cost per bag.
- Manufacturing cost breakdown.
- Packaging and operating expenses.
- Inbound freight.
- Landed cost calculations.

**C. Scenario Analysis**
- Raw material price changes.
- Transportation cost changes.
- Different production assumptions.
- Low, base and high scenarios.
- Profitability sensitivity.

**D. Go-to-Market Economics**
- Pricing analysis.
- Dealer margin calculations.
- Direct distribution economics.
- Break-even analysis.
- Channel comparison.

**E. Interactive Dashboard**
- Supplier comparison.
- Cost breakdown.
- Landed cost analysis.
- Margin analysis.
- Scenario visualisation.
- Business decision summaries.

## 6. Data Sources and Validation

The project uses publicly available supplier listings and explicitly identified assumptions for exploratory analysis.

Important data classifications:

- Public listing: Price or product information visible online.
- Verified quote: Price confirmed directly by a supplier with supporting details.
- Estimate: Value derived from available evidence.
- Assumption: Placeholder used for scenario analysis.

Public listing prices are not treated as confirmed supplier quotations.

Supplier grade, MOQ, payment terms, taxes, freight and technical suitability require further validation.

## 7. Current Progress

Completed:
- Initial Excel cost model.
- Supplier input register.
- Cost-per-bag calculation framework.
- Indicative formulation scenarios.
- Landed cost scenarios.
- Sensitivity analysis.
- Dealer versus direct comparison.
- Initial project documentation.

In progress / planned:
- Supplier data verification.
- Python calculation engine.
- Streamlit application.
- Automated supplier data collection, subject to permitted access.
- Application testing and validation.
- Final business recommendations.

## 8. Important Limitations

This is an independent analytical project. It does not use Tejas's confidential or internal business data and is not an official Tejas tool or endorsed project.

Some supplier prices are public online listing prices rather than negotiated quotations. Some manufacturing, logistics and channel inputs remain assumptions.

The indicative formulation options are not technically validated product recipes.

The model's calculations are exploratory estimates until supplier quotations, material specifications, production costs, freight rates and channel terms are independently verified.

No product should be manufactured or sold based only on this model.

## 9. Expected Final Outcome

The intended final outcome is an interactive Python-based procurement and business decision-support application.

The application will help users compare suppliers, estimate manufacturing and landed costs, test pricing scenarios and evaluate distribution economics through a single interface.

The goal is to connect procurement research, cost modelling, financial analysis and go-to-market decision-making in one practical tool.

## 10. Disclaimer

This project is developed for independent learning, analytical research and portfolio demonstration.

It does not represent actual company financials, confirmed supplier agreements or certified product formulations. All assumptions and unverified inputs should be interpreted accordingly.
