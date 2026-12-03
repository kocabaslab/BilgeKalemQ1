import json
import re
import yaml
from pathlib import Path
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from config.settings import MODELS, SAFE_OLLAMA_OPTIONS, OLLAMA_BASE_URL, CHROMA_DB_DIR
from schemas.state import AetherState, ManuscriptDraft
from services.self_cite_miner import select_relevant_self_citations


def _ask_writer(llm, system_role: str, task_prompt: str) -> str:
    full_prompt = f"SYSTEM ROLE: {system_role}\nSTRICT LANGUAGE RULE: Write ONLY in formal, publication-grade Q1 scientific English. NEVER use Turkish.\n\n{task_prompt}"
    return llm.invoke(full_prompt).content.strip()


def run_chrono_scribe(state: AetherState) -> dict:
    print("[Modül 2 - ChronoScribe] Çok aşamalı Q1 İngilizce makale yazımı (kendi yayın atıfları dahil) başlatılıyor...")
    with open(state["config_path"], "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    meta = cfg.get("makale_meta", {})
    profile = state.get("author_profile")
    style_notes = profile.model_dump_json(indent=2) if profile else "{}"

    notes_file = Path(state["raw_data_dir"]) / "deney_notlari.txt"
    exp_notes = notes_file.read_text(encoding="utf-8") if notes_file.exists() else ""
    stats_text = json.dumps(state.get("statistical_summaries", {}), ensure_ascii=False, indent=2)
    figures_text = "\n".join(f"Figure {fig.figure_number}: {fig.legend}" for fig in state.get("figures", []))

    self_cits = select_relevant_self_citations(meta.get("calisma_konusu", ""), exp_notes, max_count=5)
    self_cits_prompt = "\n".join(f"{c.cite_key}: {c.title} ({c.year})" for c in self_cits) if self_cits else "None"

    rag_context = ""
    if CHROMA_DB_DIR.exists():
        embeddings = OllamaEmbeddings(model=MODELS["embed"], base_url=OLLAMA_BASE_URL)
        db = Chroma(persist_directory=str(CHROMA_DB_DIR), embedding_function=embeddings, collection_name="past_papers")
        docs = db.similarity_search(exp_notes[:500] or meta.get("calisma_konusu", ""), k=6)
        rag_context = "\n---\n".join(d.page_content for d in docs)

    llm = ChatOllama(model=MODELS["writer"], base_url=OLLAMA_BASE_URL, keep_alive="15m", **SAFE_OLLAMA_OPTIONS)
    sys_role = f"You are a senior principal investigator publishing in Q1 journals. Adopt the author's exact academic DNA: {style_notes}"

    print("  -> 1/5: Materials and Methods (eski protokol atıflarıyla) yazılıyor...")
    methods = _ask_writer(
        llm, sys_role,
        f"""Write a comprehensive, reproducible 'Materials and Methods' section in English divided into numbered subsections (2.1., 2.2., etc.) matching the author's procedural style.
        Where standard protocols match the author's previous studies, explicitly cite them using the exact tags provided (e.g., 'as previously described [SELF_1]').
        AUTHOR'S RELEVANT PAST PAPERS:
        {self_cits_prompt}
        EXPERIMENTAL NOTES:
        {exp_notes[:5500]}
        PREVIOUS METHODS STYLE:
        {rag_context[:3000]}"""
    )

    print("  -> 2/5: Results alt başlıklarla ve gerçek verilerle yazılıyor...")
    results = _ask_writer(
        llm, sys_role,
        f"""Write a detailed 'Results' section in English organized into numbered subsections (3.1., 3.2., etc.). Report exact numerical values, fold changes, percentages, and p-values strictly from the provided datasets without fabricating any data. Reference all Figures explicitly:
        DATASETS:
        {stats_text[:5000]}
        EXPERIMENTAL NOTES:
        {exp_notes[:4000]}
        FIGURE LEGENDS:
        {figures_text}"""
    )

    print("  -> 3/5: Introduction (5 paragraf) yazılıyor...")
    intro = _ask_writer(
        llm, sys_role,
        f"""Write a thorough 5-paragraph Q1 'Introduction' in English covering: (1) broader biological/clinical context, (2) current state of the art and existing gaps, (3) mechanistic rationale of the investigated targets/compounds, (4) how this builds upon our group's previous discoveries (cite relevant [SELF_1], [SELF_2] tags naturally), and (5) summary of main findings. Insert [REF] placeholders where external literature citations belong.
        AUTHOR'S RELEVANT PAST PAPERS:
        {self_cits_prompt}
        STUDY CONTEXT:
        {exp_notes[:3500]}"""
    )

    print("  -> 4/5: Discussion ve Limitations (önceki çalışmalarla karşılaştırmalı) yazılıyor...")
    discussion = _ask_writer(
        llm, sys_role,
        f"""Write an in-depth 5-paragraph 'Discussion' in English interpreting the mechanisms, dose-dependent responses, and translational relevance of the results.
        Explicitly compare and discuss the current findings in relation to our group's previous published works using the exact tags ({self_cits_prompt}), and insert [REF] placeholders for external literature comparisons.
        Conclude with a dedicated 'Limitations of the Study' paragraph addressing genuine methodological constraints without inventing fake experiments.
        RESULTS:
        {results[:4500]}"""
    )

    print("  -> 5/5: Title, Abstract, Keywords ve Conclusions sentezleniyor...")
    meta_out = _ask_writer(
        llm, sys_role,
        f"""Provide ONLY a valid JSON object with keys 'title', 'abstract' (approx. 220 words, single paragraph, Q1 English), 'keywords' (list of 5-6 specific keywords), and 'conclusions' (1 strong paragraph).
        INTRO: {intro[:1500]}
        RESULTS: {results[:2000]}
        DISCUSSION: {discussion[:2000]}"""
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
    print("[Modül 2.5 - CiteSync] Kendi yayınlarınız ve dış literatür atıfları numaralandırılarak metne işleniyor...")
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
                if cit.cite_key in text:
                    setattr(draft, field, text.replace(cit.cite_key, f"[{idx}]"))

    for field in ["introduction", "materials_and_methods", "results", "discussion"]:
        setattr(draft, field, re.sub(r"\s*\[SELF_\d+\]", "", getattr(draft, field)))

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
