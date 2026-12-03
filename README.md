# BilgeKalemQ1

**BilgeKalemQ1**, Ubuntu 24.04 ve yerel **Ollama** modelleri üzerinde çalışan, gizlilik odaklı, uçtan uca otonom bir Q1 bilimsel makale yazım, figür küratörlüğü, çapraz atıf doğrulama ve çift turlu hakem değerlendirme sistemidir.

## Temel Özellikler

* **StyleDNA (Akademik Parmak İzi):** Araştırmacının önceki yayınlarını (PDF/DOCX) tarayarak üslup, metot sıralaması ve istatistiksel raporlama alışkanlıklarını vektör veritabanına (ChromaDB) ve JSON profiline işler.
* **Otonom Figür Küratörü (`FigureCurator` & `DataLens`):** Alt klasörlerdeki karışık Word, PowerPoint, Excel ve görsel dosyalarını ayrıştırır; bilimsel grafikleri seçer, `StyleDNA` sırasına göre numaralandırır ve sayısal verilerle tutarlı *Figure Legends* üretir.
* **Çok Aşamalı Q1 Yazar (`ChronoScribe`):** *Materials and Methods*, *Results*, *Introduction*, *Discussion* ve *Limitations* bölümlerini ayrı aşamalarda, alt başlıklarla ve yüksek akademik İngilizce ile kaleme alır.
* **Sıfır Halüsinasyon Atıf Motoru (`CiteGuard`):** Semantic Scholar ve Crossref API üzerinden gerçek literatürü tarar, DOI doğrulaması yapar ve **MLA** formatında kaynakça oluşturur.
* **Çift Turlu Q1 Hakem Döngüsü (`RigorJudge` ↔ `RefineForge`):** Yeni deney veya sahte veri üretmeden makaleyi iki kez Q1 hakemi sertliğinde denetler ve eksikleri *Limitations* bölümüne işler.
* **Submission-Ready Paket (`TemplateRenderer` & `JournalCompass`):** MDPI şablonuna uygun `.docx`, `.pdf`, bağımsız `figures/` klasörü, yazar kontrol listesi (`submission_checklist.md`) ve MDPI dergi öneri tablosu üretir.

## Hızlı Kurulum (Ubuntu 24.04)

```bash
git clone https://github.com
cd BilgeKalemQ1
chmod +x install.sh
./install.sh
```

## Kullanım

1. Eski makalelerinizi `eski_makaleler/` klasörüne koyun.
2. MDPI Word şablonunuzu `sablonlar/life-template.dot` olarak ekleyip `python sablon_hazirla.py` çalıştırın.
3. Yeni deney verilerinizi (Word, Excel, PowerPoint, grafikler) `yeni_deney_verileri/` klasörüne atın.
4. Sistemi başlatın:
```bash
./venv/bin/python main.py
```
