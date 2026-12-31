from pathlib import Path
import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio

from src.reconstructed_financial_engine import WorkbookFinancialModel
from src.workbook_hierarchy_adapter import build_hierarchy_from_workbook
from src.hierarchy_visualization import render_hierarchy_streamlit
from src.custom_recipe_store import RecipeStore
from src.supplier_scorecard import SupplierScoreStore, FACTORS, FACTOR_LABELS
from src.quotation_intake import extract_pdf_text, extract_candidate_fields, QuotationDraftStore
from src.monte_carlo import simulate_costs
from src.financial_forecast import project_monthly_economics
from src.dataframe_compat import ensure_columns
from src.procurement_optimizer import load_material_listing_summary

ROOT = Path(__file__).resolve().parent
WORKBOOK = ROOT / 'data' / 'source_workbook.xlsx'
DB = ROOT / 'data' / 'supplier_intelligence_snapshot_READ_ONLY.db'
CUSTOM_RECIPE_DB = ROOT / 'data' / 'custom_recipes.db'
recipe_store = RecipeStore(CUSTOM_RECIPE_DB)
SCORE_DB = ROOT / 'data' / 'supplier_scorecards.db'
score_store = SupplierScoreStore(SCORE_DB)
DRAFT_DB = ROOT / 'data' / 'quotation_drafts.db'
draft_store = QuotationDraftStore(DRAFT_DB)

st.set_page_config(page_title='Tile Adhesive Intelligence System | Industrial Intelligence', page_icon='🏭', layout='wide')
# One restrained visual system for every chart in the application.
_dark_template = pio.templates['plotly_dark']
_dark_template.layout.paper_bgcolor = 'rgba(0,0,0,0)'
_dark_template.layout.plot_bgcolor = 'rgba(0,0,0,0)'
_dark_template.layout.font = {'family': 'Inter, Segoe UI, Arial, sans-serif', 'color': '#E7EEF4', 'size': 12}
_dark_template.layout.title = {'font': {'color': '#F4F7FA', 'size': 16}}
_dark_template.layout.xaxis = {'gridcolor': '#293946', 'linecolor': '#526675', 'zerolinecolor': '#526675', 'tickfont': {'color': '#AFC0CD'}, 'title': {'font': {'color': '#C7D3DC'}}}
_dark_template.layout.yaxis = {'gridcolor': '#293946', 'linecolor': '#526675', 'zerolinecolor': '#526675', 'tickfont': {'color': '#AFC0CD'}, 'title': {'font': {'color': '#C7D3DC'}}}
px.defaults.template = _dark_template
px.defaults.color_discrete_sequence = ['#39B6A5', '#5D9FC4', '#D6A85D', '#8A9BA8', '#A58BC5']
px.defaults.color_continuous_scale = ['#17232D', '#246477', '#39B6A5']

st.markdown("""
<style>
:root { --canvas:#0B1218; --surface:#121D26; --surface-2:#172530; --line:#2A3B48; --line-strong:#3B5262; --ink:#EDF3F7; --muted:#9AABB8; --steel:#5D9FC4; --teal:#39B6A5; }
html, body, [class*="css"] {font-family:Inter,"Segoe UI",Arial,sans-serif;}
[data-testid="stAppViewContainer"], .stApp {background:var(--canvas); color:var(--ink);}
[data-testid="stHeader"] {background:rgba(11,18,24,.96); border-bottom:1px solid #1C2A34;}
.block-container {max-width:1680px; padding:5.25rem 2rem 3rem !important;}
[data-testid="stSidebar"] {background:#101A23; border-right:1px solid var(--line);}
[data-testid="stSidebar"] > div {padding:1.2rem .9rem;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {color:#B8C6D0!important;}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3 {color:#F0F5F8!important;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {padding:.48rem .6rem; border-radius:7px; margin:.12rem 0;}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:#1C303D;}
[data-testid="stSidebar"] div[data-baseweb="select"] > div {background:#172631; border-color:#344B5A; color:#EAF0F4;}
[data-testid="stMetric"] {background:var(--surface); padding:1rem 1.05rem; border:1px solid var(--line); border-radius:9px; box-shadow:none; min-height:104px;}
[data-testid="stMetricLabel"] {font-size:.72rem; color:#A8B8C4; font-weight:650; letter-spacing:.025em;}
[data-testid="stMetricValue"] {font-family:Inter,"Segoe UI",sans-serif; font-size:1.55rem; color:#F2F6F8; font-weight:700;}
[data-testid="stMetricDelta"] {font-size:.72rem;}
[data-testid="stDataFrame"], [data-testid="stTable"] {background:var(--surface); border:1px solid var(--line); border-radius:9px; padding:.25rem;}
.stPlotlyChart {background:var(--surface); border:1px solid var(--line); border-radius:9px; padding:.35rem;}
[data-testid="stAlert"] {background:#14232D; border:1px solid #344A58; border-radius:8px; color:#DCE6EC;}
h1,h2,h3 {font-family:Inter,"Segoe UI",Arial,sans-serif; color:#F0F5F8; letter-spacing:-.025em;}
h1 {font-size:1.85rem!important; font-weight:720!important;}
h2 {font-size:1.2rem!important; font-weight:680!important;}
h3 {font-size:1rem!important; font-weight:650!important;}
p,li {color:#C4D0D8;}
hr {border-color:var(--line);}
button[kind="primary"] {background:#197F78; border:1px solid #2A9E93; color:white; border-radius:7px; font-weight:650;}
button[kind="primary"]:hover {background:#22988D; border-color:#49C0B3;}
button[kind="secondary"] {background:#1A2A35; border:1px solid #3A5261; color:#E4EDF2; border-radius:7px;}
[data-testid="stCaptionContainer"] {color:#8FA1AE;}
div[data-testid="stSelectbox"] label, div[data-testid="stSlider"] label, div[data-testid="stNumberInput"] label, div[data-testid="stTextInput"] label, div[data-testid="stTextArea"] label, div[data-testid="stFileUploader"] label {font-weight:600; color:#C4D0D8;}
[data-baseweb="input"] > div, [data-baseweb="textarea"] > div, [data-baseweb="select"] > div {background:#17242E; border-color:#3A4F5D; color:#EAF0F4;}
input, textarea {color:#EAF0F4!important;}
[data-testid="stTabs"] button {font-weight:650; color:#AEBCC6;}
[data-testid="stTabs"] button[aria-selected="true"] {color:#55C5B6; border-bottom-color:#39B6A5;}
[data-testid="stExpander"] {background:#121D26; border:1px solid var(--line); border-radius:8px;}
.enterprise-banner {background:#14232E; border:1px solid #304653; padding:1.2rem 1.5rem; border-radius:9px; margin:0 0 1.35rem; color:#F2F6F8; display:flex; justify-content:space-between; align-items:center; gap:1rem; width:100%; box-sizing:border-box; min-height:94px;}
.enterprise-title {font-family:Inter,"Segoe UI",sans-serif; font-size:1.35rem; font-weight:760; letter-spacing:.015em; color:#F4F7F9;}
.enterprise-sub {font-size:.66rem; letter-spacing:.105em; text-transform:uppercase; color:#A9BAC6; margin-top:.42rem;}
.enterprise-status {font-size:.65rem; letter-spacing:.055em; border:1px solid #466170; background:#1A303B; padding:.42rem .65rem; border-radius:5px; color:#BDE5DF; white-space:nowrap;}
.section-kicker {font-size:.65rem; letter-spacing:.13em; text-transform:uppercase; color:#55C5B6; font-weight:750; margin-bottom:.35rem;}
.page-intro {color:#9AABB8; font-size:.88rem; margin-top:-.55rem; margin-bottom:1.1rem;}
[data-testid="stFileUploader"] section {background:#14212B; border:1px dashed #3D5969;}
@media(max-width:900px) {.block-container{padding:.8rem 1rem 2rem;}.enterprise-status{display:none;}.enterprise-title{font-size:1.1rem;}}
</style>
<div class="enterprise-banner">
 <div><div class="enterprise-title">TILE ADHESIVE INTELLIGENCE SYSTEM</div><div class="enterprise-sub">MANUFACTURING ECONOMICS &nbsp;|&nbsp; SUPPLIER INTELLIGENCE &nbsp;|&nbsp; PROCUREMENT DECISIONS</div></div>
 <div class="enterprise-status">INDUSTRIAL INTELLIGENCE &nbsp;·&nbsp; LOCAL INSTANCE</div>
</div>
""", unsafe_allow_html=True)

@st.cache_resource
def get_model():
    return WorkbookFinancialModel(WORKBOOK)

@st.cache_data
def read_db(query):
    """Read the supplied snapshot without ever writing to it."""
    if not DB.exists():
        return pd.DataFrame()
    con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
    try:
        return pd.read_sql_query(query, con)
    except (sqlite3.DatabaseError, pd.errors.DatabaseError):
        return pd.DataFrame()
    finally:
        con.close()


def ensure_columns(frame, columns):
    out = frame.copy()
    for column in columns:
        if column not in out.columns:
            out[column] = pd.NA
    return out

model = get_model()
st.sidebar.markdown('### WORKSPACE')
st.sidebar.caption('STRATEGY & OPERATIONS')
page_groups = {
    'Executive cockpit': ['Executive Overview'],
    'Product & formulation': ['Recipe Studio', 'Product Hierarchy'],
    'Market & suppliers': ['Supplier Intelligence', 'Supplier Scorecard', 'Evaluation Framework', 'Quotation Intake'],
    'Procurement operations': ['Procurement & Sourcing'],
    'Financial intelligence': ['Scenario Lab', 'Financial Analysis', 'Financial Forecast'],
    'Governance & controls': ['Data & Methodology']
}
group_choice = st.sidebar.selectbox('Workspace', list(page_groups.keys()), label_visibility='collapsed')
page = st.sidebar.radio('Section', page_groups[group_choice], label_visibility='collapsed')
st.sidebar.divider()
st.sidebar.markdown('### MODEL CONTROLS')
st.sidebar.caption('V13 · Enterprise decision-support system. Source workbook and supplier snapshot are read-only.')

recipe = st.sidebar.selectbox('Recipe', list(model.recipes.keys()))
scenario = st.sidebar.selectbox('Price scenario', ['low', 'base', 'high'], index=1)
result = model.calculate(recipe, scenario)
comparison = model.channel_comparison(result)

if page == 'Executive Overview':
    st.markdown('<div class="section-kicker">Management cockpit</div>', unsafe_allow_html=True)
    st.header('Executive Command Centre')
    st.caption('Manufacturing economics, channel contribution, logistics exposure and supplier-data readiness.')

    suppliers = read_db('SELECT supplier_id, supplier_name, city FROM suppliers')
    materials_db = read_db('SELECT material_id FROM materials')
    quotes_db = read_db("""SELECT q.*, s.supplier_name, s.city, m.material_name
        FROM quotations q JOIN suppliers s ON s.supplier_id=q.supplier_id
        JOIN materials m ON m.material_id=q.material_id""")
    leads_db = read_db('SELECT * FROM supplier_leads')
    evaluations_db = read_db('SELECT * FROM supplier_evaluations')

    regional = list(result.lane_costs.values())[1]
    far_lane = list(result.lane_costs.values())[-1]
    local_lane = list(result.lane_costs.values())[0]
    retail = comparison['retail_price_per_20kg']
    dealer_contribution = comparison['lanes'][list(result.lane_costs.keys())[1]]['dealer_contribution']
    direct_contribution = comparison['lanes'][list(result.lane_costs.keys())[1]]['direct_contribution']
    quote_count = len(quotes_db)
    verified_count = int(quotes_db['verification_status'].astype(str).str.upper().isin(['VERIFIED','CONFIRMED']).sum()) if quote_count else 0
    public_count = int((quotes_db['data_type'].astype(str).str.upper() == 'PUBLIC_LISTING').sum()) if quote_count else 0
    included_count = int(quotes_db['include_in_model'].astype(str).str.upper().isin(['Y','YES','TRUE','1']).sum()) if quote_count else 0
    supplier_count = len(suppliers)
    lead_count = len(leads_db)
    eval_count = len(evaluations_db)

    st.subheader('Manufacturing economics')
    st.caption('Modelled values for the selected recipe and price scenario. All cost figures are per 20 kg bag.')
    econ = st.columns(4)
    econ[0].metric('Factory manufacturing cost', f'₹{result.factory_cost:,.2f}', help='Raw materials, wastage, packaging, labour, power, plant overhead and inbound freight.')
    econ[1].metric('Raw material cost', f'₹{result.material_subtotal:,.2f}', help='Sum of recipe ingredient costs per 20 kg bag.')
    econ[2].metric('Wastage cost', f'₹{result.wastage_cost:,.2f}', help='Modelled material wastage allowance per 20 kg bag.')
    econ[3].metric('Material cost share', f'{(result.material_subtotal/result.factory_cost*100) if result.factory_cost else 0:.1f}%', help='Raw material cost as a share of factory manufacturing cost.')

    st.subheader('Delivered cost by lane')
    lane_cols = st.columns(3)
    for lane_col, (lane_name, lane_data) in zip(lane_cols, result.lane_costs.items()):
        lane_col.metric(lane_name.replace('Lane 1 - ', '').replace('Lane 2 - ', '').replace('Lane 3 - ', '').title(),
                        f"₹{lane_data['landed_cost']:,.2f}",
                        help=f"Modelled landed cost over {lane_data['distance_km']:,.0f} km, including linehaul and last mile.")

    st.subheader('Commercial performance')
    comm = st.columns(2)
    comm[0].metric('Dealer contribution', f'₹{dealer_contribution:,.2f}', help='Regional lane contribution before excluded commercial and corporate costs.')
    comm[1].metric('Direct contribution', f'₹{direct_contribution:,.2f}', help='Regional lane contribution before excluded commercial and corporate costs.')
    st.caption('Contribution is not net profit. Marketing, customer acquisition, warehousing, returns, working capital and company overhead are excluded.')

    st.subheader('Supplier and procurement readiness')
    readiness = st.columns(4)
    readiness[0].metric('Supplier records', f'{supplier_count:,}', help='Supplier records in the read-only snapshot.')
    readiness[1].metric('Material categories', f'{len(materials_db):,}', help='Material categories represented in the supplier database.')
    readiness[2].metric('Quotation records', f'{quote_count:,}', help='All quotation records, including public listings and unverified entries.')
    readiness[3].metric('Verified quotations', f'{verified_count:,}', help='Only records explicitly marked verified or confirmed.')
    st.caption(f"Additional controls: {lead_count:,} supplier leads and {eval_count:,} completed supplier evaluations. Public listings are not verified supplier quotations.")

    st.divider()
    left, right = st.columns([1.2, 1], gap='large')
    with left:
        st.subheader('Cost structure per 20 kg bag')
        cost_parts = [
            ('Raw materials', result.material_subtotal), ('Wastage', result.wastage_cost),
            ('Packaging', result.packaging), ('Labour & power', result.labour_power),
            ('Plant overhead', result.plant_overhead), ('Inbound freight', result.inbound_freight)
        ]
        cost_df = pd.DataFrame(cost_parts, columns=['Cost head','INR'])
        st.plotly_chart(px.bar(cost_df, x='INR', y='Cost head', orientation='h',
            title='Factory cost composition', text_auto='.0f'), width="stretch")
    with right:
        st.subheader('Delivery economics')
        lane_df = pd.DataFrame([{'Lane':k,'Distance (km)':v['distance_km'],
            'Factory cost':result.factory_cost,'Linehaul':v['linehaul'],
            'Last mile':v['last_mile'],'Landed cost':v['landed_cost']} for k,v in result.lane_costs.items()])
        st.plotly_chart(px.bar(lane_df, x='Lane', y='Landed cost', title='Landed cost by delivery lane', text_auto='.0f'), width="stretch")
        st.dataframe(lane_df, width="stretch", hide_index=True)

    st.divider()
    st.subheader('Commercial contribution snapshot')
    p1,p2,p3,p4 = st.columns(4)
    p1.metric('Dealer reference revenue', f"₹{comparison['dealer_revenue']:,.0f}")
    p2.metric('Direct reference revenue', f"₹{comparison['direct_revenue']:,.0f}")
    p3.metric('Regional dealer contribution', f'₹{dealer_contribution:,.0f}')
    p4.metric('Regional direct contribution', f'₹{direct_contribution:,.0f}')
    st.caption(f"Retail reference: ₹{retail:,.2f} per 20 kg. Source: {comparison['retail_price_source']}. Contribution is not profit.")

    st.subheader('Supplier data confidence')
    confidence = pd.DataFrame([
        {'Measure':'Public listings','Records':public_count},
        {'Measure':'Included in model','Records':included_count},
        {'Measure':'Verified / confirmed','Records':verified_count},
        {'Measure':'Unverified / other','Records':max(quote_count-verified_count,0)}
    ])
    st.plotly_chart(px.bar(confidence, x='Measure', y='Records', title='Quotation evidence status'), width="stretch")
    st.warning('Supplier listings and demo placeholders are not confirmed supplier quotations. Contribution excludes marketing, customer acquisition, warehousing, returns, working capital and company overhead.')


elif page == 'Recipe Studio':
    st.markdown('<div class="section-kicker">Product engineering</div>', unsafe_allow_html=True)
    st.header('Recipe Studio')
    st.caption('Build and test your own formulation. Quantities are entered in kg per 1,000 kg dry mix. Cost outputs are calculated per 20 kg bag.')
    st.info('Custom recipes are saved in a separate local database. Your source workbook and supplier database remain unchanged.')
    material_names = list(model.recipes['Standard'].keys())
    preset_names = list(model.recipes.keys())
    st.session_state.custom_recipes = recipe_store.list_recipes()
    left, right = st.columns([1.05, 1.35], gap='large')
    with left:
        st.subheader('Create formulation')
        recipe_name = st.text_input('Recipe name', value='My Custom Recipe')
        source_choice = st.selectbox('Start from', ['Blank recipe'] + preset_names)
        if source_choice == 'Blank recipe':
            seed = {m: 0.0 for m in material_names}
        else:
            seed = model.recipes[source_choice].copy()
        st.caption('Enter the kg of each ingredient in a 1,000 kg batch.')
        quantities = {}
        loaded_seed = st.session_state.get('custom_recipes', {}).get(st.session_state.get('recipe_to_load', ''), {})
        if loaded_seed:
            seed = loaded_seed
            for idx, material in enumerate(material_names):
                st.session_state[f'recipe_qty_{idx}'] = float(loaded_seed.get(material, 0.0))
            st.session_state.pop('recipe_to_load', None)
        for idx, material in enumerate(material_names):
            quantities[material] = st.number_input(
                material, min_value=0.0, max_value=1000.0, value=float(seed[material]),
                step=1.0, key=f'recipe_qty_{idx}'
            )
        total_kg = sum(quantities.values())
        remaining = 1000.0 - total_kg
        c1, c2 = st.columns(2)
        c1.metric('Batch total', f'{total_kg:,.1f} kg')
        c2.metric('Remaining / excess', f'{remaining:,.1f} kg')
        if total_kg > 1000.0001:
            st.error('Your formulation exceeds 1,000 kg. Reduce one or more ingredients.')
        elif total_kg < 999.9999:
            st.warning('Your formulation must total exactly 1,000 kg before saving.')
        else:
            st.success('Formulation balance is valid.')
        save_clicked = st.button('Save custom recipe', type='primary', width="stretch", disabled=(abs(total_kg-1000)>0.0001 or not recipe_name.strip()))
        if save_clicked:
            recipe_store.save(recipe_name.strip(), quantities.copy())
            st.session_state.custom_recipes = recipe_store.list_recipes()
            st.success(f'Saved "{recipe_name.strip()}" to your local recipe library.')
        if st.session_state.custom_recipes:
            st.divider()
            st.subheader('Saved recipe library')
            selected_custom = st.selectbox('Load saved recipe', list(st.session_state.custom_recipes.keys()))
            if st.button('Load selected recipe into editor', width="stretch"):
                st.session_state.recipe_to_load = selected_custom
                st.rerun()
            if st.button('Delete selected recipe', width="stretch"):
                recipe_store.delete(selected_custom)
                st.session_state.custom_recipes = recipe_store.list_recipes()
                st.rerun()
    with right:
        st.subheader('Live formulation view')
        recipe_df = pd.DataFrame([{'Material': k, 'Quantity (kg)': v, 'Share (%)': v/10} for k,v in quantities.items()])
        recipe_df = recipe_df[recipe_df['Quantity (kg)'] > 0]
        if not recipe_df.empty:
            st.plotly_chart(px.pie(recipe_df, names='Material', values='Quantity (kg)', hole=.48, title='Recipe composition by weight'), width="stretch")
            st.dataframe(recipe_df, width="stretch", hide_index=True)
        else:
            st.info('Add material quantities to see the composition.')
        st.divider()
        st.subheader('Cost simulation')
        custom_scenario = st.selectbox('Material price scenario', ['low', 'base', 'high'], index=1, key='custom_price_scenario')
        if abs(total_kg-1000) <= 0.0001:
            original = model.recipes.get('__temporary_custom__')
            model.recipes['__temporary_custom__'] = quantities.copy()
            try:
                custom_result = model.calculate('__temporary_custom__', custom_scenario)
            finally:
                model.recipes.pop('__temporary_custom__', None)
            a, b, c = st.columns(3)
            a.metric('Material cost / bag', f'₹{custom_result.material_subtotal:,.2f}')
            b.metric('Factory cost / bag', f'₹{custom_result.factory_cost:,.2f}')
            regional = list(custom_result.lane_costs.values())[1]
            c.metric('Regional landed / bag', f"₹{regional['landed_cost']:,.2f}")
            cost_rows = [{'Material': k, 'Cost per 20 kg bag (₹)': v} for k,v in custom_result.ingredient_costs.items()]
            st.plotly_chart(px.bar(pd.DataFrame(cost_rows), x='Material', y='Cost per 20 kg bag (₹)', title='Ingredient cost contribution'), width="stretch")
            st.caption('This is a modelled estimate using the workbook price assumptions. It is not a confirmed production cost or validated formulation.')
        else:
            st.warning('Complete the 1,000 kg formulation to activate cost simulation.')

elif page == 'Scenario Lab':
    st.markdown('<div class="section-kicker">Decision modelling</div>', unsafe_allow_html=True)
    st.header('Scenario Lab')
    st.caption('Stress-test raw material prices, wastage and logistics assumptions against the selected workbook recipe.')
    st.info('Scenario changes are temporary what-if assumptions. They do not overwrite your workbook or baseline price data.')
    price_shock = st.slider('Raw material price change (%)', min_value=-30, max_value=100, value=0, step=1)
    wastage_delta = st.slider('Wastage adjustment (percentage points)', min_value=-2.0, max_value=5.0, value=0.0, step=0.25)
    freight_shock = st.slider('Outbound freight change (%)', min_value=-30, max_value=100, value=0, step=1)
    selected_lane = st.selectbox('Delivery lane', list(result.lane_costs.keys()), index=1)
    base_costs = result.ingredient_costs
    shocked_material = sum(base_costs.values()) * (1 + price_shock/100)
    base_wastage = result.wastage_cost
    adjusted_wastage_pct = (base_wastage / result.material_subtotal if result.material_subtotal else 0) + wastage_delta/100
    adjusted_wastage = max(0, shocked_material * adjusted_wastage_pct)
    fixed_factory_costs = result.packaging + result.labour_power + result.plant_overhead + result.inbound_freight
    scenario_factory = shocked_material + adjusted_wastage + fixed_factory_costs
    lane = result.lane_costs[selected_lane]
    scenario_linehaul = lane['linehaul'] * (1 + freight_shock/100)
    scenario_landed = scenario_factory + scenario_linehaul + lane['last_mile']
    base_landed = lane['landed_cost']
    delta = scenario_landed - base_landed
    delta_pct = (delta/base_landed*100) if base_landed else 0
    s1,s2,s3,s4 = st.columns(4)
    s1.metric('Scenario factory cost', f'₹{scenario_factory:,.2f}', f'{scenario_factory-result.factory_cost:+,.2f}')
    s2.metric('Scenario landed cost', f'₹{scenario_landed:,.2f}', f'{delta:+,.2f} ({delta_pct:+.1f}%)')
    s3.metric('Material cost', f'₹{shocked_material:,.2f}', f'{price_shock:+}%')
    s4.metric('Adjusted wastage', f'₹{adjusted_wastage:,.2f}')
    st.subheader('Scenario vs baseline')
    comp_df = pd.DataFrame([
        {'Case':'Baseline','Factory cost':result.factory_cost,'Landed cost':base_landed},
        {'Case':'What-if','Factory cost':scenario_factory,'Landed cost':scenario_landed}
    ])
    st.plotly_chart(px.bar(comp_df, x='Case', y=['Factory cost','Landed cost'], barmode='group',
        title=f'{selected_lane} lane, ₹ per 20 kg bag'), width="stretch")
    st.subheader('Material price sensitivity')
    sensitivity_rows=[]
    for shock in [-20,-10,0,10,20,30,50,75,100]:
        mat= result.material_subtotal*(1+shock/100)
        wast= max(0, mat*adjusted_wastage_pct)
        fac=mat+wast+fixed_factory_costs
        land=fac+lane['linehaul']*(1+freight_shock/100)+lane['last_mile']
        sensitivity_rows.append({'Material price change (%)':shock,'Factory cost':fac,'Landed cost':land})
    sensitivity_df=pd.DataFrame(sensitivity_rows)
    st.plotly_chart(px.line(sensitivity_df, x='Material price change (%)', y=['Factory cost','Landed cost'],
        markers=True, title='Cost sensitivity to raw material prices'), width="stretch")
    st.dataframe(sensitivity_df, width="stretch", hide_index=True)
    st.caption('This is a deterministic sensitivity analysis, not a probability forecast or Monte Carlo simulation.')

    st.divider()
    st.subheader('Monte Carlo cost-risk simulation')
    st.caption('Explore a range of user-defined shocks. These distributions are assumptions, not measured supplier volatility.')
    mc1,mc2,mc3=st.columns(3)
    price_min=mc1.number_input('Material price shock minimum (%)',value=-10.0,step=1.0)
    price_mode=mc2.number_input('Material price shock most likely (%)',value=0.0,step=1.0)
    price_max=mc3.number_input('Material price shock maximum (%)',value=25.0,step=1.0)
    wc1,wc2,wc3=st.columns(3)
    waste_min=wc1.number_input('Other cost shock minimum (%)',value=-2.0,step=1.0)
    waste_mode=wc2.number_input('Other cost shock most likely (%)',value=0.0,step=1.0)
    waste_max=wc3.number_input('Other cost shock maximum (%)',value=8.0,step=1.0)
    if st.button('Run 10,000 cost simulations'):
        try:
            mc_result=simulate_costs(result.factory_cost,result.material_subtotal/result.factory_cost if result.factory_cost else 0,
                price_min,price_mode,price_max,waste_min,waste_mode,waste_max,10000,42)
            mca,mcb,mcc,mcd=st.columns(4)
            mca.metric('Mean factory cost',f"₹{mc_result['mean_cost']:,.2f}")
            mcb.metric('5th percentile',f"₹{mc_result['p05_cost']:,.2f}")
            mcc.metric('95th percentile',f"₹{mc_result['p95_cost']:,.2f}")
            mcd.metric('Above baseline probability',f"{mc_result['probability_cost_above_base_pct']:.1f}%")
            st.plotly_chart(px.histogram(pd.DataFrame({'Simulated factory cost / 20 kg bag (₹)':mc_result['values']}),
                x='Simulated factory cost / 20 kg bag (₹)',nbins=50,title='Monte Carlo factory cost distribution'),width="stretch")
            st.info(mc_result['assumption_note'])
        except ValueError as exc:
            st.error(str(exc))

elif page == 'Financial Analysis':
    st.markdown('<div class="section-kicker">Unit economics</div>', unsafe_allow_html=True)
    st.header('Financial Analysis')
    st.caption('All figures are per 20 kg bag unless stated otherwise.')
    k1,k2,k3,k4 = st.columns(4)
    k1.metric('Material subtotal', f'₹{result.material_subtotal:,.2f}')
    k2.metric('Wastage', f'₹{result.wastage_cost:,.2f}')
    k3.metric('Factory cost', f'₹{result.factory_cost:,.2f}')
    k4.metric('Retail reference', f"₹{comparison['retail_price_per_20kg']:,.2f}")
    st.subheader('Factory cost waterfall')
    parts = {'Raw materials': result.material_subtotal, 'Wastage': result.wastage_cost, 'Packaging': result.packaging, 'Labour & power': result.labour_power, 'Plant overhead': result.plant_overhead, 'Inbound freight': result.inbound_freight}
    chart_df = pd.DataFrame({'Cost component': list(parts.keys()), '₹ per bag': list(parts.values())})
    waterfall = go.Figure(go.Waterfall(
        name='Factory cost', orientation='v',
        x=chart_df['Cost component'].tolist() + ['Factory cost'],
        y=chart_df['₹ per bag'].tolist() + [0],
        measure=['relative'] * len(chart_df) + ['total'],
        connector={'line': {'color': '#526675', 'width': 1}},
        increasing={'marker': {'color': '#39B6A5'}},
        totals={'marker': {'color': '#5D9FC4'}},
        text=[f'₹{v:,.0f}' for v in chart_df['₹ per bag'].tolist()] + [f'₹{result.factory_cost:,.0f}'],
        textposition='outside',
    ))
    waterfall.update_layout(title='Factory cost build-up', yaxis_title='INR per 20 kg bag', showlegend=False,
                            margin={'l': 20, 'r': 20, 't': 55, 'b': 45})
    st.plotly_chart(waterfall, width="stretch")
    st.subheader('Delivery lanes')
    lane_df = pd.DataFrame([{'Lane': k, **v} for k,v in result.lane_costs.items()])
    st.dataframe(lane_df, width="stretch", hide_index=True)
    st.subheader('Ingredient cost detail')
    ing_df = pd.DataFrame([{'Ingredient': k, '₹ per 20 kg bag': v} for k,v in result.ingredient_costs.items()])
    st.dataframe(ing_df, width="stretch", hide_index=True)
    st.subheader('Scenario comparison')
    scenario_rows=[]
    for s in ['low','base','high']:
        r=model.calculate(recipe,s)
        scenario_rows.append({'Scenario':s.title(),'Material subtotal':r.material_subtotal,'Factory cost':r.factory_cost, **{k:v['landed_cost'] for k,v in r.lane_costs.items()}})
    st.dataframe(pd.DataFrame(scenario_rows), width="stretch", hide_index=True)
    st.caption('Price-source status: ' + '; '.join(sorted(set(result.price_status.values()))))
    st.subheader('Channel economics by delivery lane')
    channel_rows = []
    for lane_name, values in comparison['lanes'].items():
        channel_rows.append({'Lane':lane_name, 'Dealer contribution (₹)':values['dealer_contribution'],
            'Direct contribution (₹)':values['direct_contribution'],
            'Direct minus dealer (₹)':values['direct_minus_dealer'],
            'Direct contribution margin (%)':(values['direct_contribution_margin'] or 0)*100})
    channel_df = pd.DataFrame(channel_rows)
    st.dataframe(channel_df, width="stretch", hide_index=True)
    st.plotly_chart(px.bar(channel_df, x='Lane', y=['Dealer contribution (₹)','Direct contribution (₹)'],
        barmode='group', title='Channel contribution comparison'), width="stretch")
    st.warning(comparison['warning'])

elif page == 'Supplier Intelligence':
    st.markdown('<div class="section-kicker">Supply market</div>', unsafe_allow_html=True)
    st.header('Supplier Intelligence')
    suppliers = read_db('SELECT supplier_id, supplier_name, city FROM suppliers ORDER BY city, supplier_name')
    materials = read_db('SELECT material_id, material_name FROM materials ORDER BY material_name')
    quotes = read_db('''SELECT s.supplier_name, s.city, m.material_name, q.* FROM quotations q JOIN suppliers s ON s.supplier_id=q.supplier_id JOIN materials m ON m.material_id=q.material_id ORDER BY m.material_name, s.supplier_name''')
    quotes = ensure_columns(quotes, [
        'supplier_name','city','material_name','product_grade_spec','quoted_price_inr',
        'quoted_unit','price_inr_per_kg','moq','lead_time_days','data_type',
        'verification_status','include_in_model','source_url'
    ])
    leads = read_db('SELECT COUNT(*) AS n FROM supplier_leads')
    e1,e2,e3 = st.columns(3)
    e1.metric('Suppliers', len(suppliers)); e2.metric('Materials', len(materials)); e3.metric('Quotation records', len(quotes))
    st.info('The database snapshot is read-only. Public listings are leads for validation, not supplier-confirmed quotations.')
    if not quotes.empty:
        f1, f2, f3 = st.columns(3)
        material_filter = f1.selectbox('Material filter', ['All'] + sorted(quotes['material_name'].dropna().unique().tolist()))
        status_filter = f2.selectbox('Verification status', ['All'] + sorted(quotes['verification_status'].dropna().astype(str).unique().tolist()))
        city_filter = f3.selectbox('Supplier city', ['All'] + sorted(quotes['city'].dropna().astype(str).unique().tolist()))
        filtered = quotes.copy()
        if material_filter != 'All': filtered = filtered[filtered['material_name'] == material_filter]
        if status_filter != 'All': filtered = filtered[filtered['verification_status'].astype(str) == status_filter]
        if city_filter != 'All': filtered = filtered[filtered['city'].astype(str) == city_filter]
        q1,q2,q3,q4 = st.columns(4)
        q1.metric('Filtered records', len(filtered))
        q2.metric('Suppliers represented', filtered['supplier_name'].nunique())
        q3.metric('Materials represented', filtered['material_name'].nunique())
        q4.metric('Verified records', int(filtered['verification_status'].astype(str).str.upper().isin(['VERIFIED','CONFIRMED']).sum()))
        st.dataframe(filtered, width="stretch", hide_index=True)
        st.subheader('Quotation evidence profile')
        evidence = quotes.copy()
        evidence['verification_status'] = evidence['verification_status'].fillna('Not recorded').astype(str)
        evidence['data_type'] = evidence['data_type'].fillna('Not recorded').astype(str)
        st.plotly_chart(px.histogram(evidence, x='verification_status', color='data_type',
            title='Quotation evidence status'), width="stretch")
        priced = filtered[pd.to_numeric(filtered['price_inr_per_kg'], errors='coerce').notna()].copy()
        if not priced.empty:
            st.subheader('Indicative price comparison')
            st.caption('Only records with a numeric normalised price are shown. Treat unverified/public listings as indicative, not purchase offers.')
            st.plotly_chart(px.box(priced, x='material_name', y='price_inr_per_kg', color='verification_status',
                points='all', title='Recorded price per kg by material and verification status'), width="stretch")
            st.dataframe(priced[['supplier_name','city','material_name','product_grade_spec','price_inr_per_kg',
                'moq','lead_time_days','verification_status','source_url']], width="stretch", hide_index=True)
    else:
        st.info('No quotation records found.')
    st.subheader('Supplier directory')
    st.dataframe(suppliers, width="stretch", hide_index=True)

elif page == 'Procurement & Sourcing':
    st.markdown('<div class="section-kicker">Sourcing operations</div>', unsafe_allow_html=True)
    st.header('Procurement & Sourcing Control Tower')
    st.caption('Evidence-led sourcing readiness. Missing commercial inputs remain visible and are never estimated.')
    suppliers = read_db('SELECT supplier_id, supplier_name, city FROM suppliers')
    quotes = read_db('''SELECT q.*, s.supplier_name, s.city, m.material_name
        FROM quotations q JOIN suppliers s ON s.supplier_id=q.supplier_id
        JOIN materials m ON m.material_id=q.material_id''')
    required = ['price_inr_per_kg','moq','freight_basis','gst_tax_basis','lead_time_days','verification_status']
    quotes = ensure_columns(quotes, required + ['supplier_name','city','material_name','product_grade_spec'])
    a,b,c,d = st.columns(4)
    a.metric('Supplier records', len(suppliers))
    b.metric('Quotation records', len(quotes))
    c.metric('Verified quotations', int(quotes['verification_status'].astype(str).str.upper().isin(['VERIFIED','CONFIRMED']).sum()) if len(quotes) else 0)
    d.metric('Fully costed records', int(quotes[required].notna().all(axis=1).sum()) if len(quotes) else 0)
    st.info('A supplier is not eligible for cost optimisation until grade compatibility, capacity, purchase price, tax treatment and a fully costed route are explicitly available.')
    if not quotes.empty:
        readiness=[]
        for material, group in quotes.groupby('material_name', dropna=False):
            row={'Material':material,'Quotation records':len(group)}
            for col,label in [('price_inr_per_kg','Price captured'),('moq','MOQ captured'),('freight_basis','Freight basis captured'),('gst_tax_basis','Tax basis captured'),('lead_time_days','Lead time captured')]:
                row[label]=int(group[col].notna().sum())
            row['Verified']=int(group['verification_status'].astype(str).str.upper().isin(['VERIFIED','CONFIRMED']).sum())
            readiness.append(row)
        st.subheader('Material sourcing readiness')
        st.dataframe(pd.DataFrame(readiness), width="stretch", hide_index=True)
        st.subheader('Supplier evidence audit')
        audit=quotes[['supplier_name','city','material_name','product_grade_spec','price_inr_per_kg','moq','freight_basis','gst_tax_basis','lead_time_days','verification_status']].copy()
        st.dataframe(audit, width="stretch", hide_index=True)
    else:
        st.warning('No quotation records are available in the local snapshot.')
    st.warning('The current snapshot does not contain enough confirmed capacity, tax and route-cost evidence for a defensible procurement optimisation. No supplier winner is declared.')

    st.divider()
    st.subheader('What-if procurement optimiser')
    st.caption('Enter supplier-route inputs only when you have evidence. These inputs are a temporary scenario and are not saved to or inferred from the supplier database.')
    if 'procurement_options_v13' not in st.session_state:
        st.session_state.procurement_options_v13 = []
    with st.form('procurement_option_form'):
        p1,p2,p3 = st.columns(3)
        opt_supplier = p1.text_input('Supplier name')
        opt_id = p2.number_input('Supplier ID (scenario identifier)',min_value=1,value=1,step=1)
        opt_material = p3.text_input('Material name',value='Cement')
        p4,p5,p6 = st.columns(3)
        opt_grade = p4.text_input('Grade / specification')
        opt_purchase = p5.number_input('Purchase price (₹/kg)',min_value=0.0,value=0.0,step=0.1)
        opt_freight = p6.number_input('Freight (₹/kg)',min_value=0.0,value=0.0,step=0.1)
        p7,p8,p9 = st.columns(3)
        opt_tax = p7.number_input('Tax cost (₹/kg)',min_value=0.0,value=0.0,step=0.1)
        opt_capacity = p8.number_input('Confirmed available capacity (kg)',min_value=0.0,value=0.0,step=100.0)
        opt_moq = p9.number_input('MOQ (kg)',min_value=0.0,value=0.0,step=100.0)
        p10,p11,p12 = st.columns(3)
        opt_fixed = p10.number_input('Fixed route / handling cost (₹)',min_value=0.0,value=0.0,step=100.0)
        opt_route = p11.text_input('Route reference',value='DIRECT')
        opt_status = p12.selectbox('Evidence status',['SUPPLIER_CONFIRMED','PUBLIC_LISTING','UNVERIFIED'])
        opt_add = st.form_submit_button('Add scenario option')
    if opt_add:
        if not opt_supplier.strip() or not opt_grade.strip() or opt_capacity <= 0 or opt_purchase <= 0:
            st.error('Supplier, grade, positive price and confirmed positive capacity are required.')
        else:
            st.session_state.procurement_options_v13.append({
                'supplier_id':int(opt_id),'supplier_name':opt_supplier.strip(),'material_id':0,
                'material_name':opt_material.strip() or 'Unspecified','grade':opt_grade.strip(),
                'purchase_price_per_kg':opt_purchase,'freight_per_kg':opt_freight,
                'tax_per_kg':opt_tax,'capacity_kg':opt_capacity,'moq_kg':opt_moq,
                'fixed_cost':opt_fixed,'route_id':opt_route,'route_name':opt_route,
                'source_type':opt_status,'verification_status':opt_status
            })
            st.success('Scenario option added.')
    scenario_options = st.session_state.procurement_options_v13
    if scenario_options:
        st.dataframe(pd.DataFrame(scenario_options),width="stretch",hide_index=True)
        demand = st.number_input('Required quantity for optimisation (kg)',min_value=1.0,value=10000.0,step=500.0)
        max_sup = st.number_input('Maximum suppliers',min_value=1,value=max(1,len({x['supplier_id'] for x in scenario_options})),step=1)
        if st.button('Run procurement optimisation',type='primary'):
            try:
                from src.procurement_optimizer import SupplierRouteOption, solve_procurement
                options=[SupplierRouteOption(**x) for x in scenario_options]
                opt_result=solve_procurement(options,demand,str(scenario_options[0]['material_name']),max_suppliers=int(max_sup))
                st.session_state.last_procurement_result=opt_result.__dict__
            except Exception as exc:
                st.error(f'Optimisation could not run: {exc}')
        if st.button('Clear scenario options'):
            st.session_state.procurement_options_v13=[]
            st.session_state.pop('last_procurement_result',None)
            st.rerun()
        if st.session_state.get('last_procurement_result'):
            rr=st.session_state.last_procurement_result
            st.subheader('Optimisation result')
            st.write(f"Status: {rr['status']} · {rr['message']}")
            if rr['total_cost_inr'] is not None:
                a,b,c=st.columns(3)
                a.metric('Total scenario cost',f"₹{rr['total_cost_inr']:,.0f}")
                b.metric('Cost per kg',f"₹{rr['landed_cost_per_kg']:,.2f}")
                c.metric('Cost per 20 kg equivalent',f"₹{rr['cost_per_20kg_bag_inr']:,.2f}")
                st.dataframe(pd.DataFrame(rr['allocations']),width="stretch",hide_index=True)
                st.warning('This is an optimisation of manually entered scenario assumptions. It is not a verified supplier recommendation.')
            else:
                st.warning('No feasible allocation was found. Check demand, capacity and MOQ inputs.')
    else:
        st.info('No scenario supplier options have been entered. The solver will not invent capacity, freight, tax or supplier eligibility.')

elif page == 'Supplier Scorecard':
    st.markdown('<div class="section-kicker">Supplier governance</div>', unsafe_allow_html=True)
    st.header('Supplier Evaluation Scorecard')
    st.caption('Mentor-approved eight-factor framework. Scores are internal assessments, not verified supplier facts.')
    st.markdown("**Weighting model**")
    weights = pd.DataFrame([{"Factor": FACTOR_LABELS[k], "Weight (%)": int(v*100)} for k,v in FACTORS.items()])
    st.dataframe(weights, width="stretch", hide_index=True)
    names=read_db('SELECT supplier_name FROM suppliers ORDER BY supplier_name')
    known=names['supplier_name'].dropna().astype(str).tolist() if not names.empty else []
    with st.form('supplier_score_form'):
        supplier_name=st.selectbox('Supplier', known + ['Add a supplier manually'])
        manual_name=st.text_input('Supplier name', disabled=supplier_name!='Add a supplier manually')
        material_name=st.text_input('Material assessed')
        score_cols=st.columns(4)
        scores={}
        for col,(key,label) in zip(score_cols,FACTOR_LABELS.items()):
            scores[key]=col.slider(label,1,5,3,key=f'eight_score_{key}',help=f"Weight: {FACTORS[key]*100:.0f}%")
        notes=st.text_area('Evidence and assessment notes')
        submitted=st.form_submit_button('Save supplier assessment', type='primary')
    if submitted:
        chosen=manual_name.strip() if supplier_name=='Add a supplier manually' else supplier_name
        try:
            score=score_store.save(chosen,material_name,scores,notes)
            st.success(f'Saved weighted score: {score:.2f}/5 ({score*20:.0f}/100).')
        except ValueError as exc: st.error(str(exc))
    saved=pd.DataFrame(score_store.list_scores())
    st.subheader('Saved assessments')
    if saved.empty: st.info('No supplier assessments saved yet.')
    else:
        show_cols=['supplier_name','material_name','weighted_score','rating_out_of_100',*FACTORS.keys(),'updated_at']
        st.dataframe(saved[show_cols], width="stretch", hide_index=True)
        st.plotly_chart(px.bar(saved.sort_values('weighted_score'),x='weighted_score',y='supplier_name',color='material_name',
            orientation='h',title='Internal weighted supplier assessment',range_x=[0,5]),width="stretch")
        st.caption('Do not treat these internal ratings as procurement recommendations when supplier evidence is incomplete.')

elif page == 'Quotation Intake':
    st.markdown('<div class="section-kicker">Document intelligence</div>', unsafe_allow_html=True)
    st.header('PDF Quotation Intake & Review')
    st.caption('Extract information from local supplier PDFs. Nothing is written to the source supplier database.')
    st.warning('Extraction is an unverified draft. Review every field against the original quotation before manual entry or approval.')
    uploaded=st.file_uploader('Upload supplier quotation PDF',type=['pdf'])
    if uploaded is not None:
        try:
            pdf_text,method=extract_pdf_text(uploaded.getvalue())
            candidates=extract_candidate_fields(pdf_text)
            st.caption(f"Extraction method: {method}. Extracted text length: {len(pdf_text):,} characters.")
            if not pdf_text.strip():
                st.warning('No selectable text was found. This PDF appears scanned or image-based. OCR is not included, so candidate fields cannot be extracted from this file.')
            q1,q2=st.columns(2)
            supplier=q1.text_input('Supplier name from document')
            material=q2.text_input('Material from document')
            st.subheader('Candidate fields for human review')
            st.dataframe(pd.DataFrame([{"Field":k,"Extracted candidate":v if v is not None else "Not detected"} for k,v in candidates.items()]),width="stretch",hide_index=True)
            with st.expander('View extracted PDF text'):
                st.text_area('PDF text',pdf_text,height=260)
            if st.button('Save as pending-review draft',type='primary',disabled=not bool(pdf_text.strip())):
                draft_id=draft_store.save_draft(uploaded.name,supplier,material,pdf_text,candidates)
                st.success(f'Draft saved for review. Reference: {draft_id[:12]}')
        except Exception as exc:
            st.error(str(exc))
    drafts=pd.DataFrame(draft_store.list_drafts())
    st.subheader('Quotation review queue')
    if drafts.empty: st.info('No PDF drafts saved yet.')
    else:
        st.dataframe(drafts[['filename','supplier_name','material_name','review_status','created_at']],width="stretch",hide_index=True)
        selected=st.selectbox('Select draft to review',drafts['draft_id'].tolist(),format_func=lambda x: next((f"{r['filename']} · {r['supplier_name'] or 'Supplier not identified'}" for r in draft_store.list_drafts() if r['draft_id']==x),x))
        review_note=st.text_area('Reviewer notes',key='quotation_review_notes')
        review_status=st.selectbox('Review decision',['PENDING_REVIEW','APPROVED_FOR_MANUAL_ENTRY','REJECTED'])
        if st.button('Save review decision'):
            draft_store.review(selected,review_status,review_note)
            st.success('Review status updated in the separate draft database.')
            st.rerun()

elif page == 'Financial Forecast':
    st.markdown('<div class="section-kicker">Commercial planning</div>', unsafe_allow_html=True)
    st.header('Financial Forecast & Break-even')
    st.caption('Build a transparent monthly operating forecast using assumptions you enter.')
    x1,x2,x3=st.columns(3)
    volume=x1.number_input('Monthly sales capacity (20 kg bags)',min_value=0, value=5000, step=100)
    price=x2.number_input('Selling price per bag (₹)',min_value=0.0,value=float(comparison['retail_price_per_20kg']),step=10.0)
    variable=x3.number_input('Variable cost per bag (₹)',min_value=0.0,value=float(result.factory_cost),step=10.0)
    x4,x5=st.columns(2)
    fixed=x4.number_input('Monthly fixed costs (₹)',min_value=0.0,value=250000.0,step=10000.0)
    ramp=x5.slider('Capacity utilisation / sales ramp (%)',0,100,60,5)
    forecast=project_monthly_economics(volume,price,variable,fixed,ramp)
    st.divider()
    m1,m2,m3,m4=st.columns(4)
    m1.metric('Monthly revenue',f"₹{forecast['revenue']:,.0f}")
    m2.metric('Contribution',f"₹{forecast['contribution']:,.0f}")
    m3.metric('Operating result',f"₹{forecast['operating_result_before_excluded_items']:,.0f}")
    m4.metric('Break-even volume',f"{forecast['break_even_bags']:,.0f} bags" if forecast['break_even_bags'] is not None else 'Not reached')
    forecast_df=pd.DataFrame([{'Measure':'Revenue','Amount (₹)':forecast['revenue']},{'Measure':'Variable cost','Amount (₹)':forecast['variable_cost']},{'Measure':'Contribution','Amount (₹)':forecast['contribution']},{'Measure':'Fixed costs','Amount (₹)':forecast['fixed_costs']},{'Measure':'Operating result','Amount (₹)':forecast['operating_result_before_excluded_items']}])
    st.plotly_chart(px.bar(forecast_df,x='Measure',y='Amount (₹)',title='Monthly operating bridge'),width="stretch")
    st.warning(forecast['note'])

elif page == 'Evaluation Framework':
    st.header('Supplier Evaluation Framework')
    factors = read_db('SELECT factor_name, factor_type, scoring_direction, weight, description FROM evaluation_factors WHERE is_active=1 ORDER BY weight DESC')
    if not factors.empty:
        factors['Weight (%)'] = factors['weight'] * 100 if factors['weight'].max() <= 1 else factors['weight']
        st.dataframe(factors.drop(columns=['weight']), width="stretch", hide_index=True)
        st.plotly_chart(px.bar(factors, x='factor_name', y='Weight (%)', title='Evaluation factor weights'), width="stretch")
    evaluations = read_db('SELECT COUNT(*) AS n FROM supplier_evaluations')
    count = int(evaluations.iloc[0,0]) if not evaluations.empty else 0
    st.metric('Completed supplier evaluations', count)
    if count == 0: st.warning('No supplier evaluations are recorded yet. Do not interpret the framework weights as supplier scores.')

elif page == 'Product Hierarchy':
    st.markdown('<div class="section-kicker">Product architecture</div>', unsafe_allow_html=True)
    st.header('Product Hierarchy')
    hierarchy = build_hierarchy_from_workbook(WORKBOOK)
    h1, h2, h3 = st.columns(3)
    h1.metric('Hierarchy nodes', len(hierarchy.nodes))
    h2.metric('Recipe branches', sum(1 for n in hierarchy.nodes.values() if n.node_type == 'RECIPE'))
    h3.metric('Validation errors', len(hierarchy.validate()))
    render_hierarchy_streamlit(hierarchy)
    st.warning('Workbook-derived provisional hierarchy. Recipes and supplier options are not manufacturer-validated.')
    st.subheader('Search hierarchy')
    node_rows = []
    for node_id, node in hierarchy.nodes.items():
        node_rows.append({'Node ID': node_id, 'Type': node.node_type, 'Label': node.label,
                          'Parent ID': hierarchy.parent.get(node_id, '—'),
                          'Attributes': str(node.attributes)})
    node_df = pd.DataFrame(node_rows)
    search_term = st.text_input('Search product, specification, recipe, material or supplier')
    if search_term.strip():
        node_df = node_df[node_df.astype(str).apply(lambda col: col.str.contains(search_term,case=False,na=False)).any(axis=1)]
    st.dataframe(node_df, width="stretch", hide_index=True)
    st.caption('The current workbook defines recipe quantities per 1,000 kg batch. Supplier MOQ and price are shown only where recorded in supplier evidence, not inferred into the hierarchy.')

elif page == 'Data & Methodology':
    st.markdown('<div class="section-kicker">Model governance</div>', unsafe_allow_html=True)
    st.header('Data & Methodology')
    st.markdown('''
    - Financial inputs: `data/source_workbook.xlsx`, loaded read-only.
    - Supplier records: `data/supplier_intelligence_snapshot_READ_ONLY.db`, opened in SQLite read-only mode.
    - Cost engine: independent reconstruction of workbook formula logic. It is not the original missing source module.
    - Three recipes: Standard, High adhesion and C2-type high polymer.
    - Three price cases: Low, Base and High.
    - Three delivery lanes: local, regional and far.
    - Contribution excludes several business costs and is not equivalent to profit.
    - Public listings and demo placeholders must be validated before commercial decisions.
    ''')
    st.subheader('Input price quality')
    st.dataframe(pd.DataFrame([{'Input': k, 'Status': v} for k,v in result.price_status.items()]), width="stretch", hide_index=True)
    st.subheader('System architecture')
    st.code('''Workbook (read-only) ──> Financial Engine ──> Cost / Scenario / Lane Analysis
                                  │
SQLite Snapshot (read-only) ──> Supplier Intelligence ──> Evaluation Framework
                                  │
                                  └────────> Streamlit Dashboard''', language='text')
