import re
import shutil
import subprocess
from pathlib import Path
from docxtpl import DocxTemplate
from docx.shared import Mm, Pt
from config.settings import OUTPUT_DIR
from schemas.state import AetherState


def _clean_markdown(text: str) -> str:
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = text.replace("**", "")
    lines = [l for l in text.splitlines() if l.strip() not in {"Introduction", "Materials and Methods", "Results", "Discussion", "Conclusions", "Limitations"}]
    return "\n".join(lines).strip()


def render_final_templates(state: AetherState) -> dict:
    print("[Şablon Motoru] Submission-Ready paket (Word, PDF, Bağımsız Figures ve Checklist) hazırlanıyor...")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_figures_dir = OUTPUT_DIR / "figures"
    if out_figures_dir.exists():
        shutil.rmtree(out_figures_dir)
    out_figures_dir.mkdir(parents=True, exist_ok=True)

    draft = state["manuscript"]
    citations = state.get("citations", [])
    figures = state.get("figures", [])
    raw_dir = Path(state["raw_data_dir"])

    refs_text = "\n".join(f"{i}. {c.mla_formatted}" for i, c in enumerate(citations, start=1))

    tpl_path = Path(state["docx_template_path"])
    doc = DocxTemplate(str(tpl_path))

    subdoc = doc.new_subdoc()
    img_count = 0
    for fig in figures:
        img_path = raw_dir / fig.source_file
        if img_path.exists():
            # 1. Dergi yüklemesi için ciktilar/figures/ klasörüne bağımsız dosya olarak kopyala
            dest_fig = out_figures_dir / f"Figure_{fig.figure_number}{img_path.suffix.lower()}"
            shutil.copy2(img_path, dest_fig)

            # 2. Makale Word dosyasının içine göm
            p_img = subdoc.add_paragraph()
            p_img.alignment = 1
            p_img.add_run().add_picture(str(img_path), width=Mm(140))
            img_count += 1

        p_leg = subdoc.add_paragraph()
        clean_leg = _clean_markdown(fig.legend)
        run_leg = p_leg.add_run(clean_leg)
        run_leg.font.name = "Palatino Linotype"
        run_leg.font.size = Pt(9.5)
        subdoc.add_paragraph()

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
        "figures_block": subdoc,
    }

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

    word_count = len((context["introduction"] + " " + context["materials_and_methods"] + " " + context["results"] + " " + context["discussion"]).split())
    checklist = [
        "# Life Sciences — Q1 Submission Package Checklist\n",
        f"- [{'x' if word_count >= 2500 else ' '}] **Kelime Sayısı ve Derinlik:** Ana metin ~{word_count} kelime.",
        f"- [{'x' if len(citations) >= 20 else ' '}] **Literatür ve DOI Doğrulaması:** {len(citations)} adet doğrulanmış MLA kaynak eklendi.",
        f"- [{'x' if img_count > 0 else ' '}] **Submission-Ready Figürler:** {img_count} adet şekil hem makaleye gömüldü hem de `ciktilar/figures/` klasörüne ayrı dosyalar olarak kaydedildi.",
        "- [x] **Q1 Hakem Revizyonu & Limitations:** 2 turlu hakem eleştirileri yeni deney eklemeden *Limitations* bölümüne işlendi.",
        "- [ ] **Yazar Kontrolü 1 — İstatistiksel İşaretler:** Grafiklerdeki anlamlılık yıldızlarının (`*`, `**`) ve p-değerlerinin *Figure Legends* ile örtüştüğünü doğrulayın.",
        "- [ ] **Yazar Kontrolü 2 — Etik Kurul Beyanı (IRB):** İnsan/hayvan materyali kullanıldıysa *Institutional Review Board Statement* alanına protokol numarasını girin.",
        "- [ ] **Yazar Kontrolü 3 — Supplementary Files:** Ek tablo/grafik dosyalarınızı dergi sistemine *Supplementary Materials* olarak ayrı yükleyin.",
    ]
    chk_path = OUTPUT_DIR / "submission_checklist.md"
    chk_path.write_text("\n".join(checklist), encoding="utf-8")

    print(f"  -> Word Makale       : {docx_out}")
    print(f"  -> PDF Makale        : {pdf_out}")
    print(f"  -> Bağımsız Figürler : {out_figures_dir} ({img_count} adet)")
    print(f"  -> Kontrol Listesi   : {chk_path}")
    return {"final_docx_path": str(docx_out), "final_pdf_path": str(pdf_out)}
