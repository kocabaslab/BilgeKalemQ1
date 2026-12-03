from pathlib import Path
import yaml
from docx import Document

raw_dir = Path.home() / "BilgeKalemQ1/yeni_deney_verileri"
docx_files = list(raw_dir.glob("*.docx"))
excel_files = list(raw_dir.glob("*.xlsx")) + list(raw_dir.glob("*.xls")) + list(raw_dir.glob("*.csv"))
image_files = sorted(f for f in raw_dir.iterdir() if f.suffix.lower() in {".png", ".jpg", ".jpeg", ".tif", ".tiff"})

extracted_notes = []
study_topic = "Phosphatase inhibitors and GSA study"
for df in docx_files:
    doc = Document(str(df))
    paras = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
    if paras:
        study_topic = paras[0][:250]
    extracted_notes.append(f"=== KAYNAK: {df.name} ===\n" + "\n".join(paras))
    for t_idx, table in enumerate(doc.tables, start=1):
        rows_txt = [" | ".join(c.text.strip() for c in row.cells) for row in table.rows]
        extracted_notes.append(f"\n[Tablo {t_idx}]\n" + "\n".join(rows_txt))

(raw_dir / "deney_notlari.txt").write_text("\n\n".join(extracted_notes), encoding="utf-8")

veri_eslestirme = []
if image_files:
    for idx, img in enumerate(image_files):
        matched_tbl = excel_files[idx].name if idx < len(excel_files) else (excel_files[0].name if excel_files else None)
        veri_eslestirme.append({"dosya": img.name, "veri_tablosu": matched_tbl, "kisa_aciklama": f"Results for {img.stem}"})
else:
    for idx, tbl in enumerate(excel_files, start=1):
        veri_eslestirme.append({"dosya": f"table_data_{idx}.png", "veri_tablosu": tbl.name, "kisa_aciklama": f"Dataset from {tbl.name}"})

cfg = {
    "makale_meta": {
        "hedef_dergi": "MDPI Life",
        "calisma_konusu": study_topic,
        "anahtar_kelime_adaylari": ["phosphatase inhibitors", "GSA", "drug discovery", "enzyme inhibition"]
    },
    "yazarlar": [
        {
            "ad_soyad": "Fatih Kocabaş",
            "kurum_no": list((1,)),
            "sorumlu_yazar": True,
            "email": "fatih.kocabas@atlas.edu.tr",
            "orcid": "0000-0000-0000-0000"
        }
    ],
    "kurumlar": {
        1: "Department of Molecular Biology and Genetics, Faculty of Engineering and Natural Sciences, Istanbul Atlas University, 34408 Istanbul, Türkiye"
    },
    "tesekkur_ve_fon": "This research received no external funding.",
    "sablonlar": {
        "word_sablonu": "sablonlar/mdpi_life_sablon.docx",
        "latex_klasoru": "sablonlar/mdpi_latex"
    },
    "veri_eslestirme": veri_eslestirme
}

cfg_path = Path.home() / "BilgeKalemQ1/proje_bilgileri.yaml"
cfg_path.write_text(yaml.dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
print(f"Basarili! {len(docx_files)} Word, {len(excel_files)} Excel/CSV ve {len(image_files)} gorsel islendi.")
