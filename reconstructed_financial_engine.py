"""Reconstructed tile-adhesive financial engine from workbook formulas.
This is a reconstruction, not recovered original source code.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
from statistics import mean
from openpyxl import load_workbook

INPUTS = ["Cement (OPC)", "Sand", "Polymer powder (RDP)", "Cellulose ether (HPMC)", "Other additive (e.g. calcium formate)"]

@dataclass(frozen=True)
class CostResult:
    recipe: str
    scenario: str
    bag_size_kg: float
    ingredient_costs: dict
    material_subtotal: float
    wastage_cost: float
    packaging: float
    labour_power: float
    plant_overhead: float
    inbound_freight: float
    factory_cost: float
    lane_costs: dict
    price_status: dict
    def to_dict(self): return asdict(self)

class WorkbookFinancialModel:
    def __init__(self, workbook_path):
        self.path = Path(workbook_path)
        if not self.path.exists(): raise FileNotFoundError(self.path)
        self.wb = load_workbook(self.path, data_only=False, read_only=False)
        required = {"2_Input_Prices", "3_Dealer_Survey", "4_Assumptions", "5_Recipe"}
        if not required.issubset(self.wb.sheetnames): raise ValueError(f"Missing sheets: {required-set(self.wb.sheetnames)}")
        self.assumptions = self._read_assumptions()
        self.prices, self.price_status = self._read_prices()
        self.dealer_price, self.dealer_price_source = self._read_dealer_price()
        self.recipes = self._read_recipes()

    def _read_assumptions(self):
        ws = self.wb["4_Assumptions"]
        rows = {}
        for r in range(15, 34):
            name = ws.cell(r, 2).value
            if name: rows[str(name)] = {"low": ws.cell(r,3).value, "base": ws.cell(r,4).value, "high": ws.cell(r,5).value}
        lanes = [{"name": str(ws.cell(r,2).value), "distance_km": float(ws.cell(r,3).value)} for r in range(26,29)]
        return {
            "bag_size_kg": float(ws["D15"].value),
            "packaging": rows["Packaging (bag + printing)"],
            "labour_power": rows["Labour and power for mixing/bagging"],
            "plant_overhead": rows["Plant overhead (rent, maintenance, QC)"],
            "wastage_pct": rows["Wastage / spillage / rejects"],
            "inbound_freight_per_tonne": rows["Inbound freight on raw materials"],
            "outbound_rate_per_tonne_km": rows["Outbound freight rate (plant to customer / dealer)"],
            "last_mile": rows["Last-mile delivery and unloading"],
            "lanes": lanes,
            "channel_margin": float(ws["D32"].value), "direct_discount": float(ws["D33"].value),
            "demo_prices": {name: {"low": float(ws.cell(r,8).value), "base": float(ws.cell(r,9).value), "high": float(ws.cell(r,10).value)} for r,name in zip(range(6,11),INPUTS)},
            "demo_retail": {"low": float(ws["H11"].value), "base": float(ws["I11"].value), "high": float(ws["J11"].value)},
        }

    @staticmethod
    def _normalise_quote(price, unit, pack):
        if not isinstance(price,(int,float)) or price <= 0: return None
        unit = str(unit or "").strip().lower()
        if unit == "tonne": return float(price)/1000
        if unit == "bag": return float(price)/float(pack) if isinstance(pack,(int,float)) and pack > 0 else None
        if unit == "kg": return float(price)
        return None

    def _read_prices(self):
        ws = self.wb["2_Input_Prices"]
        grouped = {name: [] for name in INPUTS}
        for r in range(3, ws.max_row+1):
            name = ws.cell(r,2).value
            # Workbook labels include the shorter "Other additive" label,
            # while the financial model uses the canonical full ingredient name.
            if str(name or "").strip().lower() == "other additive":
                name = "Other additive (e.g. calcium formate)"
            if name not in grouped or str(ws.cell(r,14).value or "").strip().upper() != "Y": continue
            p = self._normalise_quote(ws.cell(r,7).value, ws.cell(r,8).value, ws.cell(r,9).value)
            if p is not None: grouped[name].append(p)
        prices, status = {}, {}
        for name, values in grouped.items():
            if values:
                prices[name] = {"low": min(values), "base": mean(values), "high": max(values)}
                status[name] = f"{len(values)} workbook rows marked Y; public listings, not independently confirmed"
            else:
                prices[name] = self.assumptions["demo_prices"][name]
                status[name] = "DEMO placeholder; no included usable quote"
        return prices, status

    def _read_dealer_price(self):
        ws = self.wb["3_Dealer_Survey"]
        vals=[]
        for r in range(3,ws.max_row+1):
            pack, price = ws.cell(r,7).value, ws.cell(r,8).value
            if isinstance(pack,(int,float)) and pack>0 and isinstance(price,(int,float)) and price>0: vals.append(float(price)/float(pack)*20)
        if vals: return mean(vals), f"Average of {len(vals)} numeric entries normalised to 20 kg; GST status varies"
        return self.assumptions["demo_retail"]["base"], "DEMO retail price placeholder"

    def _read_recipes(self):
        ws=self.wb["5_Recipe"]; result={}
        names=("Standard","High adhesion","C2-type high polymer")
        ingredients=("Cement (OPC)","Sand","Polymer powder (RDP)","Cellulose ether (HPMC)","Other additive (e.g. calcium formate)")
        for col, recipe in zip((3,4,5),names):
            vals=[ws.cell(r,col).value for r in range(7,12)]
            if isinstance(vals[1],str) and vals[1].startswith("="): vals[1]=1000-sum(float(x) for x in (vals[0],vals[2],vals[3],vals[4]))
            parts=dict(zip(ingredients,map(float,vals)))
            if abs(sum(parts.values())-1000)>1e-6: raise ValueError(f"{recipe} recipe does not total 1,000 kg")
            result[recipe]=parts
        return result

    def calculate(self, recipe="Standard", scenario="base"):
        if recipe not in self.recipes: raise ValueError(f"Unknown recipe: {recipe}")
        scenario=scenario.lower()
        if scenario not in {"low","base","high"}: raise ValueError("scenario must be low, base, or high")
        bag=self.assumptions["bag_size_kg"]; costs={}
        for ingredient, qty in self.recipes[recipe].items():
            costs[ingredient]=qty*bag/1000*self.prices[ingredient][scenario]
        subtotal=sum(costs.values()); wastage=subtotal*self.assumptions["wastage_pct"][scenario]
        packaging=self.assumptions["packaging"][scenario]; labour=self.assumptions["labour_power"][scenario]
        overhead=self.assumptions["plant_overhead"][scenario]
        inbound=bag/1000*self.assumptions["inbound_freight_per_tonne"][scenario]
        factory=subtotal+wastage+packaging+labour+overhead+inbound
        lanes={}
        for lane in self.assumptions["lanes"]:
            linehaul=lane["distance_km"]*self.assumptions["outbound_rate_per_tonne_km"][scenario]*bag/1000
            last=self.assumptions["last_mile"][scenario]
            lanes[lane["name"]]={"distance_km":lane["distance_km"],"linehaul":linehaul,"last_mile":last,"landed_cost":factory+linehaul+last}
        return CostResult(recipe,scenario,bag,costs,subtotal,wastage,packaging,labour,overhead,inbound,factory,lanes,dict(self.price_status))

    def channel_comparison(self, result):
        retail=self.dealer_price; dealer_rev=retail*(1-self.assumptions["channel_margin"])
        direct_rev=retail*(1-self.assumptions["direct_discount"]); rows={}
        for lane,c in result.lane_costs.items():
            dealer=dealer_rev-result.factory_cost-c["linehaul"]
            direct=direct_rev-result.factory_cost-c["linehaul"]-c["last_mile"]
            rows[lane]={"dealer_contribution":dealer,"direct_contribution":direct,"direct_minus_dealer":direct-dealer,"direct_contribution_margin":direct/direct_rev if direct_rev else None}
        return {"retail_price_per_20kg":retail,"retail_price_source":self.dealer_price_source,"dealer_revenue":dealer_rev,"direct_revenue":direct_rev,"lanes":rows,"warning":"Contribution is not profit. Marketing, customer acquisition, warehousing, returns, working capital and company overhead are excluded."}

    def close(self): self.wb.close()
