import base64
import hashlib
import json
import shutil
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
import pymupdf
import yaml
from docx import Document
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage
from config.settings import BASE_DIR, RAW_DATA_DIR, MODELS, SAFE_OLLAMA_OPTIONS, OLLAMA_BASE_URL


def _extract_pptx_text(pptx_path: Path) -> str:
    texts = []
    try:
        with zipfile.ZipFile(pptx_path) as z:
            slides = sorted([f for f in z.namelist() if f.startswith("ppt/slides/slide") and f.endswith(".xml")])
            for s in slides:
                root = ET.fromstring(z.read(s))
                slide_txt = [elem.text.strip() for elem in root.iter() if elem.tag.endswith("}t") and elem.text]
                if slide_txt:
                    texts.append(f"[{Path(s).stem}] " + " ".join(slide_txt))
    except Exception:
        pass
    return "\n".join(texts)


def _is_valid_resolution(img_path: Path) -> bool:
    try:
        doc = pymupdf.open(img_path)
        rect = doc[0].rect
        return rect.width >= 200 and rect.height >= 150
    except Exception:
        return False


def curate_and_prepare_workspace(config_path: Path):
    print("[Figür Küratörü] Alt klasörlerdeki Word, Excel, PowerPoint ve görseller derleniyor...")
    figures_dir = RAW_DATA_DIR / "figures"
    candidates_dir = RAW_DATA_DIR / "_aday_gorseller"

    for old_ext in RAW_DATA_DIR.glob("extracted_*"):
        old_ext.unlink(missing_ok=True)
    for d in (figures_dir, candidates_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    all_files = [
        f for f in RAW_DATA_DIR.rglob("*")
        if f.is_file() and "figures" not in f.parts and "_aday_gorseller" not in f.parts
    ]

    txt_files = [f for f in all_files if f.suffix.lower() in {".txt", ".md"} and f.name != "deney_notlari.txt"]
    docx_files = [f for f in all_files if f.suffix.lower() == ".docx"]
    pptx_files = [f for f in all_files if f.suffix.lower() == ".pptx"]
    excel_files = sorted([f for f in all_files if f.suffix.lower() in {".xlsx", ".xls", ".csv"}])
    direct_images = [f for f in all_files if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}]

    extracted_notes = []
    study_topic = "Scientific Research Study"
    seen_hashes = set()
    candidate_images = []

    def _register_candidate(raw_bytes: bytes, ext: str, origin: str):
        h = hashlib.md5(raw_bytes).hexdigest()
        if h in seen_hashes:
            return
        seen_hashes.add(h)
        out_p = candidates_dir / f"cand_{len(candidate_images)+1}{ext}"
        out_p.write_bytes(raw_bytes)
        if _is_valid_resolution(out_p):
            candidate_images.append((out_p, origin))
        else:
            out_p.unlink(missing_ok=True)

    for tf in txt_files:
        raw_t = tf.read_text(encoding="utf-8", errors="ignore").strip()
        if raw_t:
            first_line = raw_t.splitlines()[0].replace("Title:", "").strip()
            if first_line and study_topic == "Scientific Research Study":
                study_topic = first_line[:250]
            extracted_notes.append(f"=== TEXT NOTES: {tf.name} ===\n" + raw_t)
    for df in docx_files:
        try:
            doc = Document(str(df))
            paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            if paras and study_topic == "Scientific Research Study":
                study_topic = paras[0][:250]
            extracted_notes.append(f"=== WORD: {df.name} ===\n" + "\n".join(paras))
            for t_idx, table in enumerate(doc.tables, start=1):
                rows_txt = [" | ".join(c.text.strip() for c in row.cells) for row in table.rows]
                extracted_notes.append(f"[Table {t_idx}]\n" + "\n".join(rows_txt))
            with zipfile.ZipFile(df) as z:
                for m in z.namelist():
                    if m.startswith("word/media/"):
                        ext = Path(m).suffix.lower() or ".png"
                        _register_candidate(z.read(m), ext, df.name)
        except Exception:
            pass

    for pf in pptx_files:
        ptxt = _extract_pptx_text(pf)
        if ptxt:
            extracted_notes.append(f"=== POWERPOINT: {pf.name} ===\n" + ptxt)
        try:
            with zipfile.ZipFile(pf) as z:
                for m in z.namelist():
                    if m.startswith("ppt/media/"):
                        ext = Path(m).suffix.lower() or ".png"
                        _register_candidate(z.read(m), ext, pf.name)
        except Exception:
            pass

    for img in direct_images:
        _register_candidate(img.read_bytes(), img.suffix.lower(), img.name)

    if extracted_notes:
        (RAW_DATA_DIR / "deney_notlari.txt").write_text("\n\n".join(extracted_notes), encoding="utf-8")

    print(f"  -> {len(docx_files)} Word, {len(pptx_files)} PowerPoint, {len(excel_files)} Excel/CSV ve {len(candidate_images)} aday görsel bulundu.")

    vision_llm = ChatOllama(model=MODELS["vision"], base_url=OLLAMA_BASE_URL, keep_alive=0, **SAFE_OLLAMA_OPTIONS)
    valid_candidates = []

    for c_path, origin in candidate_images:
        try:
            img_b64 = base64.b64encode(c_path.read_bytes()).decode("utf-8")
            msg = HumanMessage(
                content=[
                    {
                        "type": "text",
                        "text": (
                            "Is this image a scientific chart, graph, microscopy, or experimental figure? "
                            "Reply ONLY in JSON: {\"is_scientific\": true, \"summary\": \"short description of axes and data\"}"
                        ),
                    },
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                ]
            )
            res = vision_llm.invoke([msg]).content
            clean_j = res[res.find("{"):res.rfind("}")+1]
            info = json.loads(clean_j)
            if info.get("is_scientific", True):
                valid_candidates.append({"path": c_path, "origin": origin, "summary": info.get("summary", f"Figure from {origin}")})
        except Exception:
            # Görsel model hata verirse geçerli çözünürlükteki adayı kaybetme
            valid_candidates.append({"path": c_path, "origin": origin, "summary": f"Experimental figure extracted from {origin}"})

    # Eğer filtreleme sonucu liste boş kaldıysa tüm geçerli adayları koru
    if not valid_candidates and candidate_images:
        valid_candidates = [{"path": p, "origin": o, "summary": f"Experimental figure from {o}"} for p, o in candidate_images]

    veri_eslestirme = []
    for fig_no, cand in enumerate(valid_candidates, start=1):
        ext = cand["path"].suffix.lower()
        final_name = f"Figure_{fig_no}{ext}"
        shutil.copy2(cand["path"], figures_dir / final_name)

        matched_tbl = str(excel_files[fig_no - 1].relative_to(RAW_DATA_DIR)) if (fig_no - 1) < len(excel_files) else (str(excel_files[0].relative_to(RAW_DATA_DIR)) if excel_files else None)
        veri_eslestirme.append({
            "dosya": f"figures/{final_name}",
            "veri_tablosu": matched_tbl,
            "kisa_aciklama": cand["summary"],
        })
        print(f"  -> Seçildi: figures/{final_name} ({cand['summary'][:60]}...)")

    shutil.rmtree(candidates_dir, ignore_errors=True)

    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    cfg.setdefault("makale_meta", {})["calisma_konusu"] = study_topic
    cfg["veri_eslestirme"] = veri_eslestirme
    config_path.write_text(yaml.dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    print(f"[Figür Küratörü] Toplam {len(veri_eslestirme)} figür '{figures_dir}' klasörüne kaydedildi.")
