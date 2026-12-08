# BilgeKalemQ1 — Otonom Yerel Q1 Bilimsel Makale ve Hakem Sistemi

**BilgeKalemQ1**, araştırmacıların deney verilerini ve geçmiş yayınlarını kullanarak **tamamen yerel Ollama modelleri** üzerinde **Q1 seviyesinde** dergiye hazır bilimsel makale üreten çok ajanlı bir yapay zeka sistemidir. Tüm işlemler Ubuntu 24.04 iş istasyonunuzda güvenle gerçekleştirilir.

---

## Sistem Mimarisi ve İş Akışı (LangGraph Pipeline)

Sistem, birbirini besleyen **7 otonom modülden** oluşur:

* **0. StyleDNA:** Eski yayınlarınızı tarayarak yazar profilinizi, metot sıralamanızı ve akademik üslubunuzu ChromaDB'ye kaydeder (`nomic-embed-text`, `qwen2.5:14b`, `ChromaDB`).
* **1. FigureCurator & DataLens:** Alt klasörlerdeki karışık Word, PowerPoint, Excel ve görsel dosyalarını ayrıştırır; çalışma konusunu ve taslak yapısını (outline) otomatik çıkarır, bilimsel grafikleri `StyleDNA` sırasına göre numaralandırır ve sayısal verilerle tutarlı *Figure Legends* yazar (`minicpm-v`, `pandas`, `openpyxl`).
* **2. ChronoScribe:** Makalenin bölümlerini (*Materials and Methods*, *Results*, *Introduction*, *Discussion*, *Limitations*, *Abstract*, *Title*) aşamalı olarak ve alt başlıklarla yüksek akademik İngilizce ile kaleme alır (`qwen2.5:14b`, `LangGraph`).
* **3. CiteGuard:** Semantic Scholar ve Crossref API üzerinden gerçek makaleleri tarar, DOI doğrular ve **MLA** kaynakça oluşturur (`Semantic Scholar API`, `Crossref`).
* **4. RigorJudge:** Taslağı Q1 dergi hakemi sertliğinde denetler (`deepseek-r1:14b`).
* **5. RefineForge:** Sahte veri veya yeni deney uydurmadan, mevcut verilerle tartışmayı derinleştirip kısıtları *Limitations* bölümüne işleyerek 2 tur revizyon yapar (`qwen2.5:14b`).
* **6. JournalCompass & TemplateRenderer:** **Life Sciences Makale Şablonu** (`sablonlar/life_sciences_sablon.docx`) üzerine metinleri, atıfları ve `References` sonrasında yer alan *Figures and Figure Legends* bölümünü işler; uygun dergileri tablo halinde sıralar (`docxtpl`, `LibreOffice`, `Playwright`).

---

## Donanım ve Sistem Gereksinimleri

* **İşletim Sistemi:** Ubuntu 24.04 LTS
* **RAM:** Minimum 32 GB (64 GB RAM önerilir)
* **İşlemci:** Çok çekirdekli CPU (`num_thread: 16`)
* **GPU:** Opsiyonel (4 GB+ VRAM destekli NVIDIA GPU)

---

## Kurulum (Ubuntu 24.04)

Depoyu klonlayıp kurulum betiğini çalıştırın:

```bash
git clone https://github.com
cd BilgeKalemQ1
chmod +x install.sh
./install.sh
```

---

## Adım Adım Kullanım

1. **Akademik Parmak İzi:** Geçmiş yayınlarınızı (PDF veya DOCX) `eski_makaleler/` klasörüne koyun.
2. **Dergi Şablonu:** Hazır **Life Sciences Makale Şablonu** (`sablonlar/life_sciences_sablon.docx`) depo içerisinde hazır gelmektedir.
3. **Künye ve Deney Verileri:** `proje_bilgileri.yaml` dosyasına yazar/kurum bilginizi girin ve yeni deney verilerinizi (Word, Excel, PowerPoint, grafikler) `yeni_deney_verileri/` klasörüne atın. Çalışma konusu, outline ve şekil eşleştirmeleri sistem tarafından otomatik çıkarılır.
4. **Makale Üretimi:** Terminalden herhangi bir dizindeyken tek komutu çalıştırın:
   ```bash
   BilgeKalemQ1MakalemiYaz
   ```

---

## Üretilen Çıktı Paketi (`ciktilar/`)

* **`BilgeKalemQ1_Manuscript.docx` & `.pdf`:** Life Sciences Makale Şablonu formatında, şekilleri ve *Figure Legends* metinleri yerleştirilmiş tamamlanmış makale dosyaları.
* **`ciktilar/figures/`:** Dergi sistemine ayrı yüklenecek yüksek çözünürlüklü figür dosyaları.
* **`submission_checklist.md` & `dergi_onerileri.md`:** Yazar kontrol listesi ve dergi önerileri.

## Teknik Rehber
Detaylı mimari, benchmark ve kullanım kılavuzu için [Teknik Rehber](docs/TECHNICAL_GUIDE_AND_BENCHMARKS.md) dosyasına bakın.
