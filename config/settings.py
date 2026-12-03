from pathlib import Path

BASE_DIR = Path.home() / "BilgeKalemQ1"
PAST_PAPERS_DIR = BASE_DIR / "eski_makaleler"
RAW_DATA_DIR = BASE_DIR / "yeni_deney_verileri"
TEMPLATES_DIR = BASE_DIR / "sablonlar"
OUTPUT_DIR = BASE_DIR / "ciktilar"
CHROMA_DB_DIR = BASE_DIR / ".chromadb"

OLLAMA_BASE_URL = "http://localhost:11434"

SAFE_OLLAMA_OPTIONS = {
    "num_thread": 16,
    "num_ctx": 16384,
    "temperature": 0.2,
}

MODELS = {
    "embed": "nomic-embed-text",
    "vision": "minicpm-v",
    "writer": "qwen2.5:14b",
    "reviewer": "deepseek-r1:14b",
}
