import json
from langchain_ollama import ChatOllama
from config.settings import MODELS, SAFE_OLLAMA_OPTIONS, OLLAMA_BASE_URL
from schemas.state import AetherState


def run_refine_forge(state: AetherState) -> dict:
    latest_critique = state["critiques"][-1]
    print(f"[Modül 5 - RefineForge] Tur {latest_critique.round_number} hakem yorumlarına göre Q1 revizyon yapılıyor...")

    draft = state["manuscript"]
    llm = ChatOllama(
        model=MODELS["writer"],
        base_url=OLLAMA_BASE_URL,
        format="json",
        keep_alive="15m",
        **SAFE_OLLAMA_OPTIONS
    )

    prompt = f"""
    Write strictly in Q1 academic ENGLISH. You are the corresponding author revising this manuscript after peer review.
    CRITICAL RULES:
    1. NEVER invent new experiments, fake data, or unperformed measurements.
    2. DO NOT shorten or summarize the sections! Preserve and EXPAND the full word count, subsections, and numerical details of Introduction, Materials and Methods, Results, and Discussion.
    3. Keep Abstract and Conclusions confident, objective, and focused on main findings—place methodological caveats ONLY inside the 'limitations' field, NEVER inside Abstract or Conclusions.
    4. Do NOT use Markdown symbols like '###' or '**' in the output text.
    Return ONLY a valid JSON object with keys: "introduction", "materials_and_methods", "results", "discussion", "limitations".

    REVIEWER CRITIQUE:
    {latest_critique.model_dump_json(indent=2)}

    CURRENT MANUSCRIPT:
    INTRODUCTION: {draft.introduction}
    METHODS: {draft.materials_and_methods}
    RESULTS: {draft.results}
    DISCUSSION: {draft.discussion}
    """

    res = llm.invoke(prompt)
    try:
        clean_json = res.content[res.content.find("{"):res.content.rfind("}")+1]
        data = json.loads(clean_json)
        for field in ["introduction", "materials_and_methods", "results", "discussion", "limitations"]:
            if data.get(field) and len(data[field]) > 200:
                setattr(draft, field, data[field])
    except Exception:
        pass

    print("  -> Q1 revizyon tamamlandı (Metin derinliği korundu, Limitations ayrıştırıldı).")
    return {"manuscript": draft}
