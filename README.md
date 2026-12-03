# BilgeKalemQ1 — Otonom Yerel Q1 Bilimsel Makale ve Hakem Sistemi

**BilgeKalemQ1**, araştırmacıların deney verilerini ve geçmiş yayınlarını kullanarak **tamamen yerel Ollama modelleri** üzerinde **Q1 seviyesinde** dergiye hazır bilimsel makale üreten çok ajanlı bir yapay zeka sistemidir. Tüm işlemler Ubuntu 24.04 iş istasyonunuzda güvenle gerçekleştirilir.

---

## Sistem Mimarisi ve İş Akışı (LangGraph Pipeline)

Sistem, birbirini besleyen **7 otonom modülden** oluşur:

* **0. StyleDNA:** Eski yayınlarınızı tarayarak yazar profilinizi ve üslubunuzu ChromaDB'ye kaydeder `[nomic-embed-text, qwen2.5:14b, ChromaDB]`.
* **1. FigureCurator & DataLens:** Çok formatlı görsel ve veri dosyalarını ayrıştırır, grafikleri sıralar ve *Figure Legends* yazar `[minicpm-v, pandas, openpyxl]`.
* **2. ChronoScribe:** Makalenin bölümlerini aşamalı olarak yüksek akademik İngilizce ile kaleme alır `[qwen2.5:14b, LangGraph]`.
* **3. CiteGuard:** Semantic Scholar ve Crossref API üzerinden gerçek makaleleri tarar, DOI doğrular ve MLA kaynakça oluşturur `[Semantic Scholar API, Crossref]`.
* **4. RigorJudge:** Taslağı Q1 dergi hakemi sertliğinde denetler `[deepseek-r1:14b]`.
* **5. RefineForge:** Veri uydurmadan, mevcut verilerle tartışmayı derinleştirip kısıtları işleyerek 2 tur revizyon yapar `[qwen2.5:14b]`.
* **6. JournalCompass & TemplateRenderer:** Resmi MDPI şablonuna metinleri ve şekilleri işler, uygun dergileri sıralar `[docxtpl, LibreOffice, Playwright]`.

---

## Donanım ve Sistem Gereksinimleri

* **İşletim Sistemi:** Ubuntu 24.04 LTS
* **RAM:** Minimum 32 GB (64 GB RAM önerilir)
* **İşlemci:** Çok çekirdekli CPU (`num_thread: 16`)
* **GPU:** Opsiyonel (4 GB+ VRAM destekli NVIDIA GPU)

---

## Kurulum ve Çalıştırma (Ubuntu 24.04)

Depoyu klonlayıp kurulum betiğini çalıştırın:

```bash
git clone "https://github.com"
cd BilgeKalemQ1
chmod +x install.sh
./install.sh
```

### Adım Adım Kullanım

1. **Akademik Parmak İzi:** Geçmiş yayınlarınızı `eski_makaleler/` klasörüne koyun.
2. **Dergi Şablonu:** MDPI şablonunuzu `sablonlar/` klasörüne ekleyip dönüştürün:
   ```bash
   libreoffice --headless --convert-to docx sablonlar/life-template.dot --outdir sablonlar/
   ./venv/bin/python sablon_hazirla.py
   ```
3. **Künye ve Veriler:** `proje_bilgileri.yaml` dosyasını düzenleyin ve yeni verilerinizi `yeni_deney_verileri/` klasörüne atın.
4. **Makale Üretimi:**
   ```bash
   ./venv/bin/python main.py
   ```

---

## Üretilen Çıktı Paketi (`ciktilar/`)

* **`BilgeKalemQ1_Manuscript.docx` & `.pdf`:** MDPI formatında tamamlanmış makale kopyaları.
* **`ciktilar/figures/`:** Yüksek çözünürlüklü figür dosyaları.
* **`submission_checklist.md` & `dergi_onerileri.md`:** Yazar kontrol listesi ve MDPI Journal Finder önerileri.

> Tam README içeriğinin detaylarını ve kod bloklarını kaynak depoda bulabilirsiniz [https://github.com].
