import json
import re
import yaml
from pathlib import Path
from langchain_ollama import ChatOllama
from config.settings import MODELS, SAFE_OLLAMA_OPTIONS, OLLAMA_BASE_URL
from schemas.state import AetherState, ManuscriptDraft
from services.self_cite_miner import select_relevant_self_citations

def _ask_writer(llm, system_role: str, task_prompt: str) -> str:
    full_prompt = (
        f"SYSTEM ROLE: {system_role}\n"
        f"STRICT RULES:\n"
        f"1. Write ONLY in formal Q1 scientific English.\n"
        f"2. NEVER fabricate experiments (do NOT invent in vivo xenografts, Western blots, or stem cell CFU assays unless explicitly present in the EXPERIMENTAL NOTES).\n"
        f"3. Put a newline after every numbered subsection title (e.g., '2.1. Cell Culture\\nCells were...').\n"
        f"4. Cite previous group papers using ONLY '[SELF_1]', '[SELF_2]' (never write 'REF [1]').\n\n{task_prompt}"
    )
    return llm.invoke(full_prompt).content.strip()

def run_chrono_scribe(state: AetherState) -> dict:
    print("[Modül 2 - ChronoScribe] Sıfır-halüsinasyon Q1 İngilizce makale yazımı başlatılıyor...")
    with open(state["config_path"], "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    meta = cfg.get("makale_meta", {})
    profile = state.get("author_profile")
    style_notes = profile.model_dump_json(indent=2) if profile else "{}"

    notes_file = Path(state["raw_data_dir"]) / "deney_notlari.txt"
    exp_notes = notes_file.read_text(encoding="utf-8") if notes_file.exists() else ""
    stats_text = json.dumps(state.get("statistical_summaries", {}), ensure_ascii=False, indent=2)
    figures_text = "\n".join(f"Figure {fig.figure_number}: {fig.legend}" for fig in state.get("figures", [])[:6])

    self_cits = select_relevant_self_citations(meta.get("calisma_konusu", ""), exp_notes, max_count=5)
    self_cits_prompt = "\n".join(f"{c.cite_key}: {c.title} ({c.year})" for c in self_cits) if self_cits else "None"

    llm = ChatOllama(model=MODELS["writer"], base_url=OLLAMA_BASE_URL, keep_alive="15m", **SAFE_OLLAMA_OPTIONS)
    sys_role = f"You are a senior principal investigator publishing in Q1 journals. CRITICAL: Ignore any biological topics (such as HSPC or cardiac cells) mentioned inside the style profile; adopt ONLY its formal tone and statistical notation, and base 100% of the manuscript topic on EXPERIMENTAL NOTES."

    print("  -> 1/5: Materials and Methods yazılıyor...")
    methods = _ask_writer(
        llm, sys_role,
        f"""Write a detailed, reproducible 'Materials and Methods' section in English divided into numbered subsections (2.1., 2.2., etc., each heading on its own line).
        Describe ONLY the methods actually performed in the EXPERIMENTAL NOTES. If spectral characterization data (e.g., 1H-NMR, 13C-NMR, FTIR, HRMS, MS peak assignments and chemical shifts) are present in the notes, include a dedicated subsection (e.g., '2.1. Chemical Characterization and Spectral Data') reporting the exact spectral peaks and refer readers to the Supplementary Materials for full spectra. Cite relevant group protocols using [SELF_1], [SELF_2].
        AUTHOR'S PAST PAPERS: {self_cits_prompt}
        EXPERIMENTAL NOTES:\n{exp_notes[:12000]}"""
    )

    print("  -> 2/5: Results yazılıyor...")
    results = _ask_writer(
        llm, sys_role,
        f"""Write a comprehensive 'Results' section in English divided into numbered subsections (3.1., 3.2., etc., each heading on its own line).
        Report exact values, concentrations, cell lines, and p-values strictly from the DATASETS and EXPERIMENTAL NOTES. Reference ONLY Figure 1 through Figure 6.
        DATASETS:\n{stats_text[:5500]}
        EXPERIMENTAL NOTES:\n{exp_notes[:9000]}
        MAIN FIGURES (1-6):\n{figures_text}"""
    )

    print("  -> 3/5: Introduction (5 paragraf) yazılıyor...")
    intro = _ask_writer(
        llm, sys_role,
        f"""Write a 5-paragraph Q1 'Introduction' in English (at least 750 words) covering: (1) biological/clinical significance, (2) current therapeutic limitations, (3) molecular mechanism of the target pathway, (4) rationale building on our group's prior studies ([SELF_1], [SELF_2]), and (5) study objectives and main findings. Use [REF] for external citations.
        AUTHOR'S PAST PAPERS: {self_cits_prompt}
        STUDY NOTES:\n{exp_notes[:8000]}"""
    )

    print("  -> 4/5: Discussion ve Limitations yazılıyor...")
    discussion = _ask_writer(
        llm, sys_role,
        f"""Write a deep 6-paragraph 'Discussion' in English (at least 900 words) analyzing structure-activity relationships, selectivity, potency comparisons, and translational implications. Compare results with our group's previous publications ({self_cits_prompt}) and use [REF] for external literature. End with a dedicated 'Limitations of the Study' paragraph.
        RESULTS:\n{results[:5000]}"""
    )

    print("  -> 5/5: Title, Abstract, Keywords ve Conclusions sentezleniyor...")
    meta_out = _ask_writer(
        llm, sys_role,
        f"""Provide ONLY a valid JSON object with keys 'title', 'abstract' (200-230 words, single paragraph, Q1 English), 'keywords' (5-6 specific terms), and 'conclusions' (1 strong paragraph).
        INTRO: {intro[:1500]}\nRESULTS: {results[:2000]}\nDISCUSSION: {discussion[:2000]}"""
    )

    try:
        meta_data = json.loads(meta_out[meta_out.find("{"):meta_out.rfind("}")+1])
    except Exception:
        meta_data = {"title": meta.get("calisma_konusu", "Research Manuscript"), "abstract": "", "keywords": [], "conclusions": ""}

    authors_list = [f"{y['ad_soyad']} {','.join(str(n) for n in y.get('kurum_no', []))}{'*' if y.get('sorumlu_yazar') else ''}" for y in cfg.get("yazarlar", [])]
    aff_list = [f"{k} {v}" for k, v in cfg.get("kurumlar", {}).items()]

    draft = ManuscriptDraft(
        title=meta_data.get("title", ""),
        authors=", ".join(authors_list),
        affiliations="; ".join(aff_list),
        abstract=meta_data.get("abstract", ""),
        keywords=meta_data.get("keywords", []),
        introduction=intro,
        materials_and_methods=methods,
        results=results,
        discussion=discussion,
        limitations="",
        conclusions=meta_data.get("conclusions", ""),
    )
    return {"manuscript": draft, "citations": self_cits}

def inject_verified_citations(state: AetherState) -> dict:
    print("[Modül 2.5 - CiteSync] Atıflar ve alt başlık düzeni temizlenerek işleniyor...")
    draft = state["manuscript"]
    citations = state.get("citations", [])
    if not citations:
        return {"manuscript": draft}

    external_start_idx = 1
    for idx, cit in enumerate(citations, start=1):
        if cit.cite_key.startswith("[SELF_"):
            external_start_idx = idx + 1
            for field in ["introduction", "materials_and_methods", "results", "discussion"]:
                text = getattr(draft, field)
                text = text.replace(f"REF {cit.cite_key}", f"[{idx}]").replace(cit.cite_key, f"[{idx}]")
                setattr(draft, field, text)

    for field in ["introduction", "materials_and_methods", "results", "discussion"]:
        cleaned = re.sub(r"\(?REF\s*\[?\d*\]?\)?", "", getattr(draft, field))
        cleaned = re.sub(r"\s*\[SELF_\d+\]", "", cleaned)
        setattr(draft, field, cleaned)

    total_cits = len(citations)
    if external_start_idx <= total_cits:
        cit_idx = external_start_idx
        for field in ["introduction", "materials_and_methods", "discussion"]:
            text = getattr(draft, field)
            while "[REF]" in text:
                end_idx = min(cit_idx + 1, total_cits)
                ref_str = f"[{cit_idx}]" if cit_idx == end_idx else f"[{cit_idx},{end_idx}]"
                text = text.replace("[REF]", ref_str, 1)
                cit_idx = external_start_idx if end_idx >= total_cits else end_idx + 1
            setattr(draft, field, text)

    return {"manuscript": draft}
