import json
from langchain_ollama import ChatOllama
from config.settings import MODELS, SAFE_OLLAMA_OPTIONS, OLLAMA_BASE_URL
from schemas.state import AetherState, ReviewCritique


def run_rigor_judge(state: AetherState) -> dict:
    current_round = state.get("review_round", 0) + 1
    print(f"[Modül 4 - RigorJudge] Q1 Hakem Değerlendirmesi (Tur {current_round}/2)...")

    draft = state["manuscript"]
    llm = ChatOllama(
        model=MODELS["reviewer"],
        base_url=OLLAMA_BASE_URL,
        format="json",
        keep_alive="10m",
        **SAFE_OLLAMA_OPTIONS
    )

    prompt = f"""
    Sen MDPI Life ve benzeri Q1 dergilerde görev yapan çok titiz bir hakemsin.
    Aşağıdaki taslağı metodolojik tutarlılık, istatistiksel yorumlama, tartışma derinliği ve çalışmanın kısıtlılıkları (Limitations) açısından eleştir.
    SADECE aşağıdaki JSON formatında yanıt ver:
    {{
      "major_concerns": ["Büyük bilimsel/metodolojik eleştiri 1", "eleştiri 2"],
      "minor_concerns": ["Dil, akış veya sunum eleştirisi 1"],
      "missing_limitations": ["Makalede mutlaka belirtilmesi gereken deneysel kısıtlılık 1"],
      "decision": "Major Revision"
    }}

    TITLE: {draft.title}
    ABSTRACT: {draft.abstract}
    METHODS: {draft.materials_and_methods[:3000]}
    RESULTS: {draft.results[:3500]}
    DISCUSSION: {draft.discussion[:3500]}
    LIMITATIONS: {draft.limitations}
    """

    res = llm.invoke(prompt)
    try:
        data = json.loads(res.content)
        critique = ReviewCritique(
            round_number=current_round,
            major_concerns=data.get("major_concerns", []),
            minor_concerns=data.get("minor_concerns", []),
            missing_limitations=data.get("missing_limitations", []),
            decision=data.get("decision", "Major Revision"),
        )
    except Exception:
        critique = ReviewCritique(round_number=current_round, major_concerns=[res.content[:1000]], decision="Major Revision")

    critiques = list(state.get("critiques", []))
    critiques.append(critique)
    print(f"  -> Tur {current_round} hakem raporu tamamlandı ({len(critique.major_concerns)} majör eleştiri).")
    return {"review_round": current_round, "critiques": critiques}
