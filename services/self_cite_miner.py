import json
import re
from pathlib import Path
import pymupdf
from docx import Document
from habanero import Crossref
from langchain_ollama import ChatOllama
from config.settings import BASE_DIR, PAST_PAPERS_DIR, MODELS, SAFE_OLLAMA_OPTIONS, OLLAMA_BASE_URL
from schemas.state import VerifiedCitation

SELF_CATALOG_FILE = BASE_DIR / "self_papers_catalog.json"


def _extract_head_text(file_path: Path) -> str:
    try:
        if file_path.suffix.lower() == ".pdf":
            doc = pymupdf.open(file_path)
            return "\n".join(doc[i].get_text("text") for i in range(min(2, len(doc))))
        elif file_path.suffix.lower() == ".docx":
            doc = Document(file_path)
            return "\n".join(p.text for p in doc.paragraphs[:30] if p.text.strip())
    except Exception:
        pass
    return ""


def build_self_papers_catalog() -> list[dict]:
    """eski_makaleler/ altındaki kendi yayınlarını tarar ve DOI/MLA bilgilerini önbelleğe alır."""
    if SELF_CATALOG_FILE.exists():
        return json.loads(SELF_CATALOG_FILE.read_text(encoding="utf-8"))

    print("[SelfCiteMiner] Eski yayınlarınız taranıyor ve kendi atıf kataloğunuz oluşturuluyor...")
    files = [f for f in PAST_PAPERS_DIR.rglob("*") if f.is_file() and f.suffix.lower() in {".pdf", ".docx"}]
    cr = Crossref()
    catalog = []
    seen_dois = set()

    for f in files:
        head_txt = _extract_head_text(f)
        if not head_txt.strip():
            continue
        doi_match = re.search(r"(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)", head_txt)
        if not doi_match:
            continue
        doi = doi_match.group(1).rstrip(".")
        if doi in seen_dois:
            continue
        try:
            res = cr.works(ids=doi)
            item = res["message"]
            title = item.get("title", [f.stem])[0]
            journal = item.get("container-title", ["Academic Journal"])[0]
            year = item.get("published", {}).get("date-parts", [[2022]])[0][0]
            raw_authors = item.get("author", [])
            authors = [f"{a.get('family', '')}, {a.get('given', '')}".strip(", ") for a in raw_authors]
            author_str = (
                f"{authors[0]}, et al."
                if len(authors) > 2
                else (", and ".join(authors) + "." if authors else "Kocabas, Fatih, et al.")
            )
            mla = f'{author_str} "{title}." {journal}, {year}, https://doi.org{doi}.'

            catalog.append({
                "file": f.name,
                "title": title,
                "authors": authors,
                "year": year,
                "journal": journal,
                "doi": doi,
                "mla": mla,
                "summary": head_txt[:800].replace("\n", " "),
            })
            seen_dois.add(doi)
        except Exception:
            continue

    SELF_CATALOG_FILE.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  -> {len(catalog)} adet kendi yayının DOI ile doğrulandı ve kataloğa eklendi.")
    return catalog


def select_relevant_self_citations(study_topic: str, exp_notes: str, max_count: int = 5) -> list[VerifiedCitation]:
    """Yeni çalışmayla en alakalı kendi eski yayınlarını seçer."""
    catalog = build_self_papers_catalog()
    if not catalog:
        return []

    llm = ChatOllama(model=MODELS["writer"], base_url=OLLAMA_BASE_URL, format="json", keep_alive="5m", **SAFE_OLLAMA_OPTIONS)
    titles_txt = "\n".join(f"{i}: {p['title']} ({p['year']})" for i, p in enumerate(catalog))
    prompt = f"""
    Select ONLY publications from the author's previous works below that are directly relevant (return empty list [] if none match) in methodology or biological topic to the current study.
    CURRENT STUDY: {study_topic} | {exp_notes[:1000]}
    AUTHOR'S PREVIOUS PAPERS:
    {titles_txt}
    Return ONLY a JSON object: {{"selected_indices": [0, 1, ...]}}
    """
    selected = []
    try:
        res = llm.invoke(prompt).content
        indices = json.loads(res[res.find("{"):res.rfind("}")+1]).get("selected_indices", [])[:max_count]
        for idx, i in enumerate(indices, start=1):
            if 0 <= i < len(catalog):
                p = catalog[i]
                selected.append(
                    VerifiedCitation(
                        cite_key=f"[SELF_{idx}]",
                        title=p["title"],
                        authors=p["authors"],
                        year=p["year"],
                        journal=p["journal"],
                        doi=p["doi"],
                        mla_formatted=p["mla"],
                        verified=True,
                    )
                )
    except Exception:
        pass
    return selected
