# BilgeKalemQ1 — Otonom Yerel Q1 Bilimsel Makale ve Hakem Sistemi

**BilgeKalemQ1**, araştırmacıların deney verilerini ve geçmiş yayınlarını kullanarak **tamamen yerel Ollama modelleri** üzerinde **Q1 seviyesinde** bilimsel makale üreten çok ajanlı bir yapay zeka sistemidir.

## Sistem Mimarisi (7 Otonom Modül)
- **StyleDNA:** Yazar üslubunu ChromaDB'ye kaydeder `[nomic-embed-text, qwen2.5:14b, ChromaDB]`.
- **FigureCurator & DataLens:** Dosyaları ayrıştırır, konu ve taslak yapısını (outline) çıkarır `[minicpm-v, pandas, openpyxl]`.
- **ChronoScribe:** Bölümleri akademik İngilizce ile kaleme alır `[qwen2.5:14b, LangGraph]`.
- **CiteGuard:** Kaynakça ve DOI doğrular `[Semantic Scholar API, Crossref]`.
- **RigorJudge & RefineForge:** Q1 hakem denetimi ve çok turlu revizyon yapar `[deepseek-r1:14b, qwen2.5:14b]`.
- **JournalCompass & TemplateRenderer:** Şablon ve dergi eşleştirmesi sağlar `[docxtpl, LibreOffice, Playwright]`.

## Kullanım
1. Geçmiş yayınları `eski_makaleler/` klasörüne ekleyin.
2. Yeni verileri `yeni_deney_verileri/` klasörüne atın (konu ve outline otomatik çıkarılır).
3. Terminalde tek komutu çalıştırın:
   ```bash
   BilgeKalemQ1MakalemiYaz
   ```
