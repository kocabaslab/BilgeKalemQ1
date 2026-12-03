import base64
from pathlib import Path
import yaml
import pandas as pd
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage
from config.settings import MODELS, SAFE_OLLAMA_OPTIONS, OLLAMA_BASE_URL
from schemas.state import AetherState, FigureSpec


def _encode_image(image_path: Path) -> str:
    return base64.b64encode(image_path.read_bytes()).decode("utf-8")


def _summarize_table(table_path: Path) -> str:
    if not table_path.exists():
        return ""
    xls = pd.ExcelFile(table_path)
    parts = [f"Excel: {table_path.name} (Sheets: {xls.sheet_names})"]
    for sheet in xls.sheet_names[:4]:
        df = xls.parse(sheet)
        parts.append(f"Sheet '{sheet}':\n{df.head(12).to_string()}")
    return "\n".join(parts)[:3000]


def run_data_lens(state: AetherState) -> dict:
    print("[Modül 1 - DataLens] Grafikler ve Excel tabloları İngilizce olarak analiz ediliyor...")
    with open(state["config_path"], "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    raw_dir = Path(state["raw_data_dir"])
    mappings = cfg.get("veri_eslestirme", [])

    vision_llm = ChatOllama(
        model=MODELS["vision"],
        base_url=OLLAMA_BASE_URL,
        keep_alive=0,
        **SAFE_OLLAMA_OPTIONS
    )

    figures = []
    stat_summaries = {}

    for idx, item in enumerate(mappings, start=1):
        img_file = raw_dir / item["dosya"]
        tbl_name = item.get("veri_tablosu")
        data_summary = _summarize_table(raw_dir / tbl_name) if tbl_name else ""
        if tbl_name:
            stat_summaries[tbl_name] = data_summary

        legend_text = f"Figure {idx}. Experimental quantification of small-molecule phosphatase inhibitors (ALX, AS19, BPV) compared to DMSO control."
        if img_file.exists():
            img_b64 = _encode_image(img_file)
            msg = HumanMessage(
                content=[
                    {
                        "type": "text",
                        "text": (
                            f"Write a publication-grade Q1 scientific Figure Legend in ENGLISH starting strictly with 'Figure {idx}.'.\n"
                            f"CRITICAL: Read the exact axis labels on the image (e.g., '% of UCB MNCs', 'FD in Cell Viability /Norm. to DMSO'). Do NOT misidentify cell types as PBMCs or HUVECs unless written on the graph.\n"
                            f"Aligned dataset info: {data_summary[:1500]}\n"
                            f"Describe the bars, concentrations (0.1 µM, 1 µM, 10 µM), compounds (DMSO, ALX, AS19, BPV), and statistical trends in 3-4 concise academic sentences."
                        ),
                    },
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                ]
            )
            res = vision_llm.invoke([msg])
            legend_text = res.content.strip()
            if not legend_text.startswith(f"Figure {idx}"):
                legend_text = f"Figure {idx}. {legend_text}"

        figures.append(
            FigureSpec(
                figure_number=idx,
                source_file=item["dosya"],
                title=f"Figure {idx}",
                legend=legend_text,
                linked_data_summary=data_summary,
            )
        )
        print(f"  -> Figure {idx} ({item['dosya']}) altyazısı oluşturuldu.")

    return {"figures": figures, "statistical_summaries": stat_summaries}
