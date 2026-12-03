import argparse
import yaml
from pathlib import Path
from config.settings import BASE_DIR, PAST_PAPERS_DIR, RAW_DATA_DIR
from schemas.state import ManuscriptDraft
from graph.workflow import build_aetherpress_graph
from services.figure_curator import curate_and_prepare_workspace


def main():
    parser = argparse.ArgumentParser(description="BilgeKalem Q1 - Tam Otonom Bilimsel Makale Sistemi")
    parser.add_argument("--config", default=str(BASE_DIR / "proje_bilgileri.yaml"), help="Proje YAML dosyası")
    args = parser.parse_args()

    cfg_path = Path(args.config).resolve()
    curate_and_prepare_workspace(cfg_path)
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))

    sablonlar = cfg.get("sablonlar", {})
    initial_state = {
        "config_path": str(cfg_path),
        "past_papers_dir": str(PAST_PAPERS_DIR),
        "raw_data_dir": str(RAW_DATA_DIR),
        "docx_template_path": str(BASE_DIR / sablonlar.get("word_sablonu", "sablonlar/life_sciences_sablon.docx")),
        "latex_template_dir": str(BASE_DIR / sablonlar.get("latex_klasoru", "sablonlar/mdpi_latex")),
        "author_profile": None,
        "figures": [],
        "statistical_summaries": {},
        "manuscript": ManuscriptDraft(),
        "citations": [],
        "unverified_claims": [],
        "review_round": 0,
        "critiques": [],
        "journal_recommendations": [],
        "final_docx_path": "",
        "final_pdf_path": "",
    }

    print("=== BilgeKalem Q1 Başlatılıyor ===")
    app = build_aetherpress_graph()
    final_state = app.invoke(initial_state)
    print("\n=== Süreç Tamamlandı! ===")
    print(f"Word Çıktısı      : {final_state.get('final_docx_path')}")
    print(f"PDF Çıktısı       : {final_state.get('final_pdf_path')}")
    print(f"Kontrol Listesi   : {BASE_DIR / 'ciktilar/submission_checklist.md'}")
    print(f"Dergi Raporu      : {BASE_DIR / 'ciktilar/dergi_onerileri.md'}")


if __name__ == "__main__":
    main()
