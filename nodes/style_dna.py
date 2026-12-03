import json
import re
from pathlib import Path
import pymupdf
from docx import Document
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config.settings import MODELS, SAFE_OLLAMA_OPTIONS, OLLAMA_BASE_URL, CHROMA_DB_DIR, BASE_DIR
from schemas.state import AetherState, AuthorProfile

CACHE_FILE = BASE_DIR / "author_profile.json"


def _extract_text_from_file(file_path: Path) -> str:
    if file_path.suffix.lower() == ".pdf":
        doc = pymupdf.open(file_path)
        return "\n".join(page.get_text("text") for page in doc)
    elif file_path.suffix.lower() == ".docx":
        doc = Document(file_path)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    return ""


def run_style_dna(state: AetherState) -> dict:
    if CACHE_FILE.exists():
        print("[Modül 0 - StyleDNA] Kayıtlı yazar profili önbellekten yükleniyor...")
        profile = AuthorProfile(**json.loads(CACHE_FILE.read_text(encoding="utf-8")))
        return {"author_profile": profile}

    print("[Modül 0 - StyleDNA] Eski makaleler analiz ediliyor ve akademik parmak izi çıkarılıyor...")
    past_dir = Path(state["past_papers_dir"])
    files = [f for f in past_dir.rglob("*") if f.is_file() and f.suffix.lower() in {".pdf", ".docx"}]

    if not files:
        return {"author_profile": AuthorProfile()}

    all_texts, figure_snippets, methods_snippets = [], [], []
    for f in files:
        text = _extract_text_from_file(f)
        if not text.strip():
            continue
        all_texts.append({"source": f.name, "text": text})
        figs = re.findall(r"((?:Figure|Fig\.)\s+\d+[\.:].*?)(?=\n\n|\Z)", text, re.DOTALL)
        figure_snippets.extend(figs[:5])
        m_match = re.search(r"(Materials and Methods|Experimental Section|Methods)(.*?)(Results|Discussion)", text, re.DOTALL | re.IGNORECASE)
        if m_match:
            methods_snippets.append(m_match.group(2)[:2500])

    if not CHROMA_DB_DIR.exists():
        splitter = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=200)
        docs, metadatas = [], []
        for item in all_texts:
            chunks = splitter.split_text(item["text"])
            docs.extend(chunks)
            metadatas.extend([{"source": item["source"]}] * len(chunks))
        embeddings = OllamaEmbeddings(model=MODELS["embed"], base_url=OLLAMA_BASE_URL)
        Chroma.from_texts(texts=docs, embedding=embeddings, metadatas=metadatas, persist_directory=str(CHROMA_DB_DIR), collection_name="past_papers")

    llm = ChatOllama(model=MODELS["writer"], base_url=OLLAMA_BASE_URL, format="json", keep_alive="10m", **SAFE_OLLAMA_OPTIONS)
    prompt = f"""
    Aşağıdaki Metot ve Şekil açıklamalarından yazarın akademik yazım DNA'sını çıkar ve SADECE JSON döndür:
    {{
      "figure_ordering_logic": ["Şekil sıralama mantığı adım 1", "adım 2"],
      "figure_legend_style": "Şekil altı yazılarının dil ve yapı özeti",
      "methods_subsection_order": ["Alt başlık 1", "Alt başlık 2"],
      "statistical_reporting_style": ["İstatistiksel ifade kalıpları"],
      "prose_style_notes": "Genel akademik üslup, cümle yapısı ve geçiş kelimesi tercihleri",
      "preferred_phrases": ["Sık kullanılan akademik kalıplar"]
    }}
    METOT KESİTLERİ: {chr(10).join(methods_snippets)[:6000]}
    ŞEKİL AÇIKLAMALARI: {chr(10).join(figure_snippets)[:4000]}
    """
    response = llm.invoke(prompt)
    try:
        profile = AuthorProfile(**json.loads(response.content))
    except Exception:
        profile = AuthorProfile(prose_style_notes=response.content[:1000])

    CACHE_FILE.write_text(profile.model_dump_json(indent=2), encoding="utf-8")
    print(f"  -> StyleDNA profili kaydedildi: {CACHE_FILE}")
    return {"author_profile": profile}
