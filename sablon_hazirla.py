from pathlib import Path
from docx import Document
from docx.shared import Pt

src = next((Path.home() / "BilgeKalemQ1/sablonlar").glob("*.doc*"), None)
dst = Path.home() / "BilgeKalemQ1/sablonlar/life_sciences_sablon.docx"

doc = Document(str(src))

for p in doc.paragraphs:
    txt = p.text.strip()
    if txt == "Title":
        p.text = "{{title}}"
    elif "Firstname Lastname" in txt:
        p.text = "{{authors}}"
    elif "Affiliation" in txt and "Department" not in txt:
        p.text = "{{affiliations}}"
    elif "e-mail@e-mail.com" in txt:
        p.text = "* Correspondence: {{correspondence_email}}"
    elif "A single paragraph of about 200 words maximum" in txt:
        p.text = "{{abstract}}"
    elif "keyword 1; keyword 2; keyword 3" in txt:
        p.text = "{{keywords}}"

intro_found = False
to_remove = []
for p in doc.paragraphs:
    if p.text.strip().startswith("0. How to Use This Template"):
        intro_found = True
    if intro_found:
        to_remove.append(p)

for p in to_remove:
    p._element.getparent().remove(p._element)

for tbl in doc.tables[1:]:
    tbl._element.getparent().remove(tbl._element)

sections = [
    ("1. Introduction", "{{introduction}}"),
    ("2. Materials and Methods", "{{materials_and_methods}}"),
    ("3. Results", "{{results}}"),
    ("4. Discussion", "{{discussion}}"),
    ("5. Conclusions", "{{conclusions}}"),
    ("Author Contributions:", "{{author_contributions}}"),
    ("Funding:", "{{funding}}"),
    ("Institutional Review Board Statement:", "{{irb_statement}}"),
    ("Data Availability Statement:", "The data presented in this study are available on request from the corresponding author."),
    ("Conflicts of Interest:", "The authors declare no conflict of interest."),
    ("References", "{{references}}"),
    ("Figures and Figure Legends", ""),
]

for heading, tag in sections:
    h = doc.add_paragraph()
    run_h = h.add_run(heading)
    run_h.bold = True
    run_h.font.name = "Palatino Linotype"
    run_h.font.size = Pt(10)

    if tag:
        body = doc.add_paragraph()
        run_b = body.add_run(tag)
        run_b.font.name = "Palatino Linotype"
        run_b.font.size = Pt(10)

# 6 adet bağımsız resim + hemen altında Figure Legend yuvası ekle
for i in range(1, 7):
    p_img = doc.add_paragraph()
    p_img.alignment = 1
    p_img.add_run(f"{{{{fig_img_{i}}}}}")

    p_leg = doc.add_paragraph()
    r_leg = p_leg.add_run(f"{{{{fig_leg_{i}}}}}")
    r_leg.font.name = "Palatino Linotype"
    r_leg.font.size = Pt(9.5)

doc.save(str(dst))
print(f"InlineImage destekli temiz şablon oluşturuldu: {dst}")
