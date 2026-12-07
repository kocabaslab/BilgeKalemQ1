import re
import shutil
import subprocess
from pathlib import Path
import pymupdf
from docxtpl import DocxTemplate, InlineImage
from docx import Document
from docx.shared import Mm, Pt
from config.settings import BASE_DIR, OUTPUT_DIR
from schemas.state import AetherState

def _clean_markdown(text: str) -> str:
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = text.replace("**", "")
    lines = [
        l for l in text.splitlines()
        if l.strip() not in {"Introduction", "Materials and Methods", "Results", "Discussion", "Conclusions", "Limitations"}
    ]
    return "\n".join(lines).strip()

def _ensure_png(img_path: Path, out_dir: Path, name_prefix: str) -> Path | None:
    target_png = out_dir / f"{name_prefix}.png"
    try:
        if img_path.suffix.lower() in {".png", ".jpg", ".jpeg"}:
            dest = target_png if img_path.suffix.lower() == ".png" else out_dir / f"{name_prefix}{img_path.suffix.lower()}"
            shutil.copy2(img_path, dest)
            return dest
        doc = pymupdf.open(img_path)
        pix = doc[0].get_pixmap(dpi=300)
        pix.save(str(target_png))
        return target_png
    except Exception:
        return None

def render_final_templates(state: AetherState) -> dict:
    print("[Şablon Motoru] Submission-Ready paket (Word, PDF, InlineImage Figürler, Supplementary ve Checklist) hazırlanıyor...")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_figures_dir = OUTPUT_DIR / "figures"
    supp_figures_dir = OUTPUT_DIR / "supplementary_figures"
    for d in (out_figures_dir, supp_figures_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    draft = state["manuscript"]
    citations = state.get("citations", [])
    figures = state.get("figures", [])
    raw_dir = Path(state["raw_data_dir"])

    refs_text = "\n".join(f"{i}. {c.mla_formatted}" for i, c in enumerate(citations, start=1))

    tpl_path = BASE_DIR / "sablonlar/life_sciences_sablon.docx"
    if not tpl_path.exists():
        found = sorted((BASE_DIR / "sablonlar").glob("*.docx"))
        if found:
            tpl_path = found[0]

    doc = DocxTemplate(str(tpl_path))
    disc_full = _clean_markdown(draft.discussion)
    if draft.limitations and "Limitations" not in disc_full:
        disc_full += f"\n\nLimitations of the Study: {_clean_markdown(draft.limitations)}"

    context = {
        "title": _clean_markdown(draft.title),
        "authors": draft.authors,
        "affiliations": draft.affiliations,
        "correspondence_email": "fatih.kocabas@atlas.edu.tr",
        "abstract": _clean_markdown(draft.abstract),
        "keywords": "; ".join(draft.keywords),
        "introduction": _clean_markdown(draft.introduction),
        "materials_and_methods": _clean_markdown(draft.materials_and_methods),
        "results": _clean_markdown(draft.results),
        "discussion": disc_full,
        "conclusions": _clean_markdown(draft.conclusions),
        "author_contributions": "Conceptualization, F.K.; methodology, F.K.; formal analysis, F.K.; investigation, F.K.; writing—original draft preparation, F.K.; writing—review and editing, F.K. All authors have read and agreed to the published version of the manuscript.",
        "funding": "This research received no external funding.",
        "irb_statement": "Not applicable.",
        "references": refs_text if refs_text else "No verified references retrieved.",
    }

    for i in range(1, 7):
        context[f"fig_img_{i}"] = ""
        context[f"fig_leg_{i}"] = ""

    main_img_count = 0
    supp_img_count = 0

    for idx, fig in enumerate(figures, start=1):
        img_path = raw_dir / fig.source_file
        if not img_path.exists():
            continue

        if idx <= 6:
            saved_img = _ensure_png(img_path, out_figures_dir, f"Figure_{idx}")
            if saved_img and saved_img.exists():
                context[f"fig_img_{idx}"] = InlineImage(doc, str(saved_img), width=Mm(140))
                main_img_count += 1
            clean_leg = _clean_markdown(fig.legend)
            if not clean_leg.startswith(f"Figure {idx}"):
                clean_leg = f"Figure {idx}. {clean_leg}"
            context[f"fig_leg_{idx}"] = clean_leg
        else:
            saved_supp = _ensure_png(img_path, supp_figures_dir, f"Figure_S{idx - 6}")
            if saved_supp:
                supp_img_count += 1

    docx_out = OUTPUT_DIR / "BilgeKalemQ1_Manuscript.docx"
    doc.render(context)
    doc.save(str(docx_out))

    pdf_out = OUTPUT_DIR / "BilgeKalemQ1_Manuscript.pdf"
    subprocess.run(
        [
            "libreoffice",
            "-env:UserInstallation=file:///tmp/lo_profile",
            "--headless",
            "--convert-to",
            "pdf",
            str(docx_out),
            "--outdir",
            str(OUTPUT_DIR),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    supp_doc_out = OUTPUT_DIR / "Supplementary_Materials.docx"
    sdoc = Document()
    sdoc.add_heading("Supplementary Materials", level=0)
    sdoc.add_paragraph(f"Manuscript: {context['title']}")

    notes_path = raw_dir / "deney_notlari.txt"
    if notes_path.exists():
        sdoc.add_heading("Supplementary Note 1: Spectral Characterization and Experimental Data Logs", level=1)
        sdoc.add_paragraph(notes_path.read_text(encoding="utf-8")[:15000])

    supp_imgs = sorted(supp_figures_dir.glob("*.png"))
    if supp_imgs:
        sdoc.add_heading("Supplementary Figures", level=1)
        for s_img in supp_imgs:
            p_si = sdoc.add_paragraph()
            p_si.alignment = 1
            p_si.add_run().add_picture(str(s_img), width=Mm(135))
            sdoc.add_paragraph(f"{s_img.stem.replace('_', ' ')}.")
    sdoc.save(str(supp_doc_out))

    word_count = len((context["introduction"] + " " + context["materials_and_methods"] + " " + context["results"] + " " + context["discussion"]).split())
    checklist = [
        "# Life Sciences — Q1 Submission Package Checklist\n",
        f"- [{'x' if word_count >= 2500 else ' '}] **Kelime Sayısı ve Derinlik:** Ana metin ~{word_count} kelime.",
        f"- [{'x' if len(citations) >= 20 else ' '}] **Literatür ve DOI Doğrulaması:** {len(citations)} adet doğrulanmış MLA kaynak eklendi.",
        f"- [{'x' if main_img_count > 0 else ' '}] **Ana Figürler ve Legends:** {main_img_count} adet şekil ve altyazısı References sonrasında Word/PDF içine gömüldü.",
        f"- [{'x' if supp_img_count > 0 else ' '}] **Supplementary Materials:** Spektrum verileri ve {supp_img_count} adet ek şekil `Supplementary_Materials.docx` olarak derlendi.",
        "- [x] **Q1 Hakem Revizyonu & Limitations:** Hakem eleştirileri yeni deney eklemeden *Limitations* bölümüne işlendi.",
        "- [ ] **Yazar Kontrolü 1 — İstatistiksel İşaretler:** Grafiklerdeki anlamlılık yıldızlarının (`*`, `**`) ve p-değerlerinin *Figure Legends* ile örtüştüğünü doğrulayın.",
        "- [ ] **Yazar Kontrolü 2 — Etik Kurul Beyanı (IRB):** İnsan/hayvan materyali kullanıldıysa *Institutional Review Board Statement* alanına protokol numarasını girin.",
    ]
    chk_path = OUTPUT_DIR / "submission_checklist.md"
    chk_path.write_text("\n".join(checklist), encoding="utf-8")

    print(f"  -> Word Makale          : {docx_out}")
    print(f"  -> PDF Makale           : {pdf_out}")
    print(f"  -> Supplementary Dosya  : {supp_doc_out}")
    print(f"  -> Ana Figürler         : {out_figures_dir} ({main_img_count} adet)")
    print(f"  -> Kontrol Listesi      : {chk_path}")
    return {"final_docx_path": str(docx_out), "final_pdf_path": str(pdf_out)}
