# Tile Adhesive Cost & Unit Economics Analysis

An independent business analytics project examining the cost structure, landed cost, supplier pricing and channel economics of a 20 kg cement-based tile adhesive bag.

## Project objective

Build a transparent model that answers:

- What are the material and operating cost components of one 20 kg bag?
- How do supplier prices affect manufacturing cost?
- How does inbound and outbound freight change landed cost?
- Which cost inputs create the largest sensitivity?
- Under stated assumptions, how does dealer distribution compare with direct selling?

## Current deliverable

The current working deliverable is an Excel cost model with nine worksheets:

1. Read Me
2. Input Prices
3. Dealer Survey
4. Assumptions
5. Recipe
6. Cost Per Bag
7. Sensitivity
8. Margin vs Dealer
9. Formula Guide

The workbook includes supplier listing references, unit conversions, low/base/high cost cases, indicative formulation options, three delivery lanes, sensitivity analysis and a dealer-versus-direct comparison.

## Important status and limitations

This is an independent project. It does not use Tejas's confidential or internal data, and it is not an official Tejas tool or an endorsed project.

Some supplier prices are public online listing prices, not negotiated or confirmed quotations. Online listing prices may have incomplete tax, MOQ, freight, grade or payment-term information. Some inputs and operating costs remain assumptions. The recipe options are indicative research inputs, not a manufacturer's validated formulation and not Tejas's recipe.

The workbook's formula checks indicate whether rows and model inputs are populated. They do not prove that a supplier, price, material grade or formulation is technically suitable or commercially verified.

Treat all outputs as exploratory estimates until the relevant supplier quotes, specifications, freight rates, production costs and channel terms are validated.

## Current technology

- Microsoft Excel for the existing cost model.
- Python and Streamlit are planned for the next development phase. The application has not yet been built.

## Repository structure

- `workbook/`: current Excel model.
- `docs/project_scope.md`: problem, scope and analytical approach.
- `docs/current_progress.md`: completed work and validation gaps.
- `docs/next_steps.md`: planned Python/Streamlit development.
- `data/supplier_validation_template.csv`: blank template for recording verified supplier quote details.

## How to review the workbook

Open `workbook/Tejas_Tile_Adhesive_Cost_Model_v6.3.xlsx` and start with the `1_Read_Me` worksheet. Read the assumptions and status notes before interpreting any calculated output.

## Planned next phase

Develop a Python-based decision-support application with a Streamlit interface. The intended workflow is to maintain a structured supplier-price register, calculate cost and landed-cost scenarios, compare supplier options, and display sensitivity and channel economics. Automated collection from third-party marketplaces will only be implemented if permitted by the relevant platform terms and access rules. A manual CSV/Excel import route will remain available.

## Disclaimer

This project is for learning and portfolio demonstration. It is not investment, engineering, product certification or procurement advice. No product formulation should be manufactured or sold based only on this model. Technical formulation requires qualified validation and testing.
