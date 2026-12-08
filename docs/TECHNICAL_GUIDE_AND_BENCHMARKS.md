# BilgeKalemQ1: Privacy-Preserving Local Multi-Agent Scientific Manuscript System

**Author:** Fatih Kocabas (Istanbul Atlas University)  
**Repository:** https://github.com  
**License:** MIT License  

## 1. Overview & Privacy Architecture
**BilgeKalemQ1** is an offline, multi-agent scientific writing framework built on **LangGraph** and **Ollama**. All embeddings, vision-language figure parsing, manuscript synthesis, and peer review run locally on Ubuntu 24.04 without exposing unpublished datasets to external cloud servers.

## 2. Seven-Module Pipeline
* **Module 0 — StyleDNA (`nodes/style_dna.py`):** Indexes prior PDF/DOCX papers into ChromaDB (`nomic-embed-text`) and caches stylistic rules (`author_profile.json`) without leaking previous research topics.
* **Module 1 — FigureCurator & DataLens (`services/figure_curator.py`, `nodes/data_lens.py`):** Extracts embedded media from DOCX/PPTX, deduplicates via MD5, filters low-resolution artifacts (`< 200x150 px`), summarizes Excel/CSV sheets, and generates figure legends via `minicpm-v`.
* **Module 2 — ChronoScribe & SelfCiteMiner (`nodes/chrono_scribe.py`, `services/self_cite_miner.py`):** Drafts sections sequentially (*Methods*, *Results*, *Introduction*, *Discussion & Limitations*, *Abstract*) via `qwen2.5:14b` and injects domain-relevant self-citations from `self_papers_catalog.json`.
* **Module 3 — CiteGuard & CiteSync (`nodes/cite_guard.py`):** Queries **Semantic Scholar** and **Crossref** APIs, validates DOIs, formats **MLA** references, and inserts sequential citations.
* **Module 4 & 5 — RigorJudge & RefineForge (`nodes/rigor_judge.py`, `nodes/refine_forge.py`):** Executes adversarial peer review (`deepseek-r1:14b`) and anti-fabrication revision (`qwen2.5:14b`), isolating caveats into *Limitations*.
* **Module 6 — TemplateRenderer (`services/template_renderer.py`):** Populates `sablonlar/life_sciences_sablon.docx` with `InlineImage` figures (300 DPI), compiles PDF via LibreOffice, bundles overflow plots into `Supplementary_Materials.docx`, and generates `submission_checklist.md`.

## 3. Benchmark Results

| Pipeline | Engine | Time (s) | DOI Validity | Hallucination | Cloud Leakage |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **BilgeKalemQ1 v1.0.0** | Local Multi-Agent (`num_thread=8`) | 322.6 | 100.0% | 0.0% | Zero |
| **Single-Prompt Baseline** | Unconstrained LLM | 25.0 | 64.0% | 36.0% | High (if Cloud) |

## 4. Quick Start
1. Run `./install.sh` on Ubuntu 24.04 (32–64 GB RAM recommended).
2. Add past papers to `eski_makaleler/` and raw experimental files to `yeni_deney_verileri/`.
3. Execute `BilgeKalemQ1MakalemiYaz` from any directory.
