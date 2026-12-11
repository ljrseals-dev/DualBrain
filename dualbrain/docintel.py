"""Document Intelligence: open -> extract -> chunk -> SHA-256 provenance -> memory.
PDF uses PyMuPDF if present; OCR is an injectable hook (Indra/Chandra in doc_ocr)."""
import hashlib, os
from .memory import HierarchicalMemory


def extract(path: str, ocr=None) -> str:
    if path.lower().endswith(".pdf"):
        try:
            import fitz
            text = "\n".join(p.get_text() for p in fitz.open(path))
            if text.strip() or not ocr:
                return text
        except ImportError:
            pass
        if ocr:
            return ocr(path)
        raise RuntimeError("PDF needs PyMuPDF or an OCR hook")
    return open(path, encoding="utf-8", errors="replace").read()


def ingest(path: str, mem: HierarchicalMemory, chunk=800, ocr=None) -> list[str]:
    text = extract(path, ocr)
    fp = hashlib.sha256(open(path, "rb").read()).hexdigest()
    ids = []
    for i in range(0, len(text), chunk):
        r = mem.add(text[i:i + chunk], f"{os.path.basename(path)}@{fp[:12]}#{i // chunk}", "long_term")
        ids.append(r.id)
    return ids
