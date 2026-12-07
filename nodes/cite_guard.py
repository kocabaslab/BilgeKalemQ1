import json
import requests
from habanero import Crossref
from langchain_ollama import ChatOllama
from config.settings import MODELS, SAFE_OLLAMA_OPTIONS, OLLAMA_BASE_URL
from schemas.state import AetherState, VerifiedCitation

def _format_mla(authors: list[str], title: str, journal: str, year: int, doi: str) -> str:
    clean_doi = doi.lstrip("/")
    if not authors:
        author_str = "Anonymous."
    elif len(authors) == 1:
        author_str = f"{authors[0]}."
    elif len(authors) == 2:
        author_str = f"{authors[0]}, and {authors[1]}."
    else:
        author_str = f"{authors[0]}, et al."
    return f'{author_str} "{title}." {journal}, {year}, https://doi.org{clean_doi.lstrip("/")}.'

def _search_semantic_scholar(query: str, limit: int = 5) -> list[dict]:
    url = "https://semanticscholar.org"
    params = {"query": query, "limit": limit, "fields": "title,authors,year,venue,externalIds"}
    try:
        r = requests.get(url, params=params, timeout=10)
        if r.status_code == 200:
            return r.json().get("data", [])
    except Exception:
        pass
    return []

def run_cite_guard(state: AetherState) -> dict:
    print("[Modül 3 - CiteGuard] Aktif çalışma konusuna özel literatür taranıyor...")
    draft = state["manuscript"]
    verified_list = list(state.get("citations", []))
    seen_dois = {c.doi for c in verified_list}

    llm = ChatOllama(model=MODELS["writer"], base_url=OLLAMA_BASE_URL, format="json", keep_alive="5m", **SAFE_OLLAMA_OPTIONS)
    q_prompt = f"""
    Generate 8 specific English academic search queries strictly matching the exact biological targets, compounds, and cancer types in this manuscript:
    TITLE: {draft.title}
    ABSTRACT: {draft.abstract}
    Return ONLY JSON: {{"queries": ["query 1", "query 2", ...]}}
    """
    try:
        queries = json.loads(llm.invoke(q_prompt).content).get("queries", [])
    except Exception:
        queries = [draft.title]

    for q in queries[:8]:
        for p in _search_semantic_scholar(q, limit=4):
            ext = p.get("externalIds") or {}
            doi = (ext.get("DOI") or "").lstrip("/")
            title = p.get("title", "")
            if not doi or doi in seen_dois or not title:
                continue
            authors = [a.get("name", "") for a in (p.get("authors") or [])]
            mla = _format_mla(authors, title, p.get("venue") or "Academic Journal", p.get("year") or 2023, doi)
            verified_list.append(VerifiedCitation(cite_key=q, title=title, authors=authors, year=p.get("year") or 2023, journal=p.get("venue") or "Academic Journal", doi=doi, mla_formatted=mla))
            seen_dois.add(doi)

    if len(verified_list) < 25:
        cr = Crossref()
        for q in queries:
            if len(verified_list) >= 28:
                break
            try:
                res = cr.works(query=q, limit=4, filter={"type": "journal-article"})
                for item in res["message"]["items"]:
                    doi = item.get("DOI", "").lstrip("/")
                    title = item.get("title", [""])[0]
                    if not doi or doi in seen_dois or not title or ".s00" in doi.lower():
                        continue
                    journal = item.get("container-title", ["Academic Journal"])[0]
                    year = item.get("published", {}).get("date-parts", [[2023]])[0][0]
                    authors = [f"{a.get('family', '')}, {a.get('given', '')}".strip(", ") for a in item.get("author", [])]
                    mla = _format_mla(authors, title, journal, year, doi)
                    verified_list.append(VerifiedCitation(cite_key=q, title=title, authors=authors, year=year, journal=journal, doi=doi, mla_formatted=mla))
                    seen_dois.add(doi)
            except Exception:
                continue

    print(f"  -> Toplam {len(verified_list)} adet konuya özel kaynak MLA formatında hazırlandı.")
    return {"citations": verified_list, "unverified_claims": []}
