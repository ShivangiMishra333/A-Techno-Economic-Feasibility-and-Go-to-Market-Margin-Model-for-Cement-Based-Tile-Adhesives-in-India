"""Local PDF quotation intake. Extracted fields remain drafts until human approval."""
from pathlib import Path
import hashlib
import sqlite3
from datetime import datetime, timezone

def extract_pdf_text(file_bytes: bytes) -> tuple[str, str]:
    if not file_bytes:
        raise ValueError("The uploaded PDF is empty.")
    try:
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(file_bytes))
        text = "\n".join((page.extract_text() or "") for page in reader.pages)
        return text, "pypdf text extraction"
    except ImportError as exc:
        raise RuntimeError("PDF support is not installed. Install pypdf from requirements_dashboard.txt.") from exc
    except Exception as exc:
        raise ValueError(f"Could not read this PDF: {exc}") from exc

def extract_candidate_fields(text: str) -> dict:
    import re
    patterns = {
        "price": r"(?i)(?:price|rate|basic rate)\s*[:=-]?\s*(?:INR|Rs\.?|₹)?\s*([0-9,]+(?:\.[0-9]+)?)",
        "moq": r"(?i)(?:MOQ|minimum order quantity)\s*[:=-]?\s*([0-9,]+(?:\.[0-9]+)?)\s*(kg|mt|tonnes?|bags?)?",
        "lead_time_days": r"(?i)(?:lead time|delivery time)\s*[:=-]?\s*([0-9]+)\s*days?",
        "gst": r"(?i)GST\s*[:=-]?\s*([0-9]+(?:\.[0-9]+)?)\s*%",
    }
    out={}
    for key, pattern in patterns.items():
        match=re.search(pattern,text or "")
        out[key]=match.group(1).replace(",","") if match else None
        if key=="moq" and match:
            out["moq_unit"] = match.group(2) or None
    return out

class QuotationDraftStore:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(self.path) as con:
            con.execute("""CREATE TABLE IF NOT EXISTS quotation_drafts(
                draft_id TEXT PRIMARY KEY, filename TEXT NOT NULL, supplier_name TEXT,
                material_name TEXT, extracted_text TEXT NOT NULL, extracted_fields TEXT NOT NULL,
                review_status TEXT NOT NULL DEFAULT 'PENDING_REVIEW', reviewer_notes TEXT DEFAULT '',
                created_at TEXT NOT NULL)""")
    def save_draft(self,filename,supplier_name,material_name,text,fields):
        import json
        digest=hashlib.sha256((filename+text).encode("utf-8","ignore")).hexdigest()
        with sqlite3.connect(self.path) as con:
            con.execute("""INSERT OR REPLACE INTO quotation_drafts
                (draft_id,filename,supplier_name,material_name,extracted_text,extracted_fields,review_status,created_at)
                VALUES (?,?,?,?,?,?, 'PENDING_REVIEW', ?)""",
                (digest,filename,supplier_name,material_name,text,json.dumps(fields,ensure_ascii=False),datetime.now(timezone.utc).isoformat()))
        return digest
    def list_drafts(self):
        import json
        with sqlite3.connect(self.path) as con:
            con.row_factory=sqlite3.Row
            rows=con.execute("SELECT * FROM quotation_drafts ORDER BY created_at DESC").fetchall()
        out=[]
        for r in rows:
            d=dict(r); d["extracted_fields"]=json.loads(d["extracted_fields"]); out.append(d)
        return out
    def review(self,draft_id,status,notes=""):
        if status not in {"PENDING_REVIEW","APPROVED_FOR_MANUAL_ENTRY","REJECTED"}:
            raise ValueError("Unsupported review status")
        with sqlite3.connect(self.path) as con:
            cur=con.execute("UPDATE quotation_drafts SET review_status=?,reviewer_notes=? WHERE draft_id=?",
                            (status,notes,draft_id))
            return cur.rowcount>0
