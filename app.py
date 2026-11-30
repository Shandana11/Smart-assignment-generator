import io
import re
import json
import streamlit as st
import matplotlib.pyplot as plt
from openai import OpenAI
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

st.set_page_config(page_title="Smart Assignment Generator", page_icon="📚", layout="wide")

st.markdown("""
<style>
.main {max-width: 1100px; padding-top: 1.5rem;}
.stApp {background: #f7f8fc;}
div[data-testid="stForm"] {background: white; padding: 1.2rem; border-radius: 14px; border: 1px solid #e7eaf1;}
h1 {color: #24345b;}
</style>
""", unsafe_allow_html=True)

st.title("📚 Smart Assignment Generator")
st.caption("Create clear, structured assignments and download them as editable Word documents.")

with st.sidebar:
    st.header("Document design")
    font_name = st.selectbox("Font", ["Arial", "Times New Roman", "Calibri", "Georgia"])
    font_size = st.selectbox("Body font size", [10, 11, 12, 13, 14], index=2)
    heading_color = st.color_picker("Heading colour", "#234E70")
    body_color = st.color_picker("Text colour", "#222222")
    page_color = st.color_picker("Page background (Word)", "#FFFFFF")
    alignment_choice = st.selectbox("Paragraph alignment", ["Justified", "Left", "Right"])
    line_spacing = st.selectbox("Line spacing", ["1.0", "1.15", "1.5", "2.0"], index=2)
    page_border = st.checkbox("Add page border", value=True)
    cover_page = st.checkbox("Add cover page", value=True)
    page_numbers = st.checkbox("Add page numbers", value=True)

def hex_rgb(value):
    value = value.lstrip("#")
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))

def add_page_border(section, color="234E70", sz="12"):
    sectPr = section._sectPr
    pgBorders = OxmlElement("w:pgBorders")
    pgBorders.set(qn("w:offsetFrom"), "page")
    for edge in ("top", "left", "bottom", "right"):
        tag = OxmlElement(f"w:{edge}")
        tag.set(qn("w:val"), "single")
        tag.set(qn("w:sz"), sz)
        tag.set(qn("w:space"), "18")
        tag.set(qn("w:color"), color)
        pgBorders.append(tag)
    sectPr.append(pgBorders)

def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    fldChar1 = OxmlElement("w:fldChar")
    fldChar1.set(qn("w:fldCharType"), "begin")
    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = " PAGE "
    fldChar2 = OxmlElement("w:fldChar")
    fldChar2.set(qn("w:fldCharType"), "end")
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)

def add_rich_line(doc, text, style=None, alignment=None, font_name="Arial",
                  font_size=12, color="222222", bold=False):
    p = doc.add_paragraph(style=style)
    if alignment is not None:
        p.alignment = alignment
    # Basic **bold** support
    chunks = re.split(r"(\*\*.*?\*\*)", text)
    for chunk in chunks:
        if not chunk:
            continue
        is_bold = chunk.startswith("**") and chunk.endswith("**")
        value = chunk[2:-2] if is_bold else chunk
        r = p.add_run(value)
        r.bold = is_bold or bold
        r.font.name = font_name
        r.font.size = Pt(font_size)
        r.font.color.rgb = hex_rgb(color)
    return p

def markdown_to_docx(doc, markdown, settings):
    lines = markdown.splitlines()
    body_align = {
        "Justified": WD_ALIGN_PARAGRAPH.JUSTIFY,
        "Left": WD_ALIGN_PARAGRAPH.LEFT,
        "Right": WD_ALIGN_PARAGRAPH.RIGHT
    }[settings["alignment"]]
    spacing = float(settings["line_spacing"])
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("### "):
            p = add_rich_line(doc, line[4:], font_name=settings["font"], font_size=settings["size"] + 1,
                              color=settings["heading"], bold=True)
        elif line.startswith("## "):
            p = add_rich_line(doc, line[3:], font_name=settings["font"], font_size=settings["size"] + 3,
                              color=settings["heading"], bold=True)
        elif line.startswith("# "):
            p = add_rich_line(doc, line[2:], font_name=settings["font"], font_size=settings["size"] + 5,
                              color=settings["heading"], bold=True)
        elif line.startswith(("- ", "* ")):
            p = add_rich_line(doc, line[2:], style="List Bullet", font_name=settings["font"],
                              font_size=settings["size"], color=settings["body"])
            p.alignment = body_align
        elif re.match(r"^\d+[\.)]\s+", line):
            p = add_rich_line(doc, re.sub(r"^\d+[\.)]\s+", "", line), style="List Number",
                              font_name=settings["font"], font_size=settings["size"], color=settings["body"])
            p.alignment = body_align
        else:
            p = add_rich_line(doc, line, font_name=settings["font"], font_size=settings["size"],
                              color=settings["body"])
            p.alignment = body_align
        p.paragraph_format.line_spacing = spacing
        p.paragraph_format.space_after = Pt(7)

def make_docx(answer, title, subject, student, institution, settings, graph_rows=None):
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    if settings["border"]:
        add_page_border(section, settings["heading"].lstrip("#").upper())

    if settings["cover"]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(110)
        r = p.add_run(title or "Assignment")
        r.bold = True
        r.font.name = settings["font"]
        r.font.size = Pt(26)
        r.font.color.rgb = hex_rgb(settings["heading"])
        for label, value in [("Subject", subject), ("Student", student), ("Institution", institution)]:
            if value.strip():
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                rr = p.add_run(f"{label}: {value}")
                rr.font.name = settings["font"]
                rr.font.size = Pt(14)
        doc.add_page_break()

    markdown_to_docx(doc, answer, settings)

    if graph_rows:
        try:
            labels, values = zip(*graph_rows)
            fig, ax = plt.subplots(figsize=(7, 4))
            ax.bar(labels, values)
            ax.set_title("Assignment Data")
            ax.set_ylabel("Value")
            plt.xticks(rotation=25, ha="right")
            plt.tight_layout()
            image_stream = io.BytesIO()
            fig.savefig(image_stream, format="png", dpi=180)
            plt.close(fig)
            image_stream.seek(0)
            doc.add_picture(image_stream, width=Inches(5.8))
        except Exception:
            pass

    if settings["numbers"]:
        add_page_number(section.footer.paragraphs[0])
    output = io.BytesIO()
    doc.save(output)
    output.seek(0)
    return output

with st.form("assignment_form"):
    st.subheader("Assignment details")
    c1, c2 = st.columns(2)
    with c1:
        subject = st.text_input("Subject name", placeholder="e.g. Introduction to Psychology")
        topic = st.text_input("Assignment title / topic", placeholder="e.g. Theories of learning")
        student = st.text_input("Student name (optional)")
        institution = st.text_input("College / university (optional)")
        academic_level = st.selectbox("Academic level", ["School", "College", "Undergraduate", "Master's", "Other"])
    with c2:
        word_count = st.number_input("Required word count", min_value=100, max_value=10000, value=800, step=100)
        language = st.selectbox("Language", ["Simple English", "Urdu", "Simple Urdu", "English (formal)"])
        answer_type = st.selectbox("Answer format", ["Detailed assignment", "Short question answers", "Essay", "Report", "Notes"])
        tone = st.selectbox("Writing style", ["Simple and natural", "Clear academic", "Very easy for beginners"])
        include_examples = st.checkbox("Include relevant examples", value=True)
        include_references = st.checkbox("Include references / suggested sources", value=True)
    question = st.text_area("Question / instructions", height=160, placeholder="Paste the complete assignment question here...")
    extra = st.text_area("Extra instructions (optional)", placeholder="Mention required headings, textbook chapters, marking rubric, etc.")
    graph_input = st.text_area("Optional graph data (one row per line: label,value)", placeholder="Sales,20\nCosts,12\nProfit,8")
    submitted = st.form_submit_button("✨ Generate assignment", use_container_width=True)

if submitted:
    if not subject.strip() or not question.strip():
        st.error("Please enter both the subject name and assignment question.")
    else:
        try:
            api_key = st.secrets.get("GROQ_API_KEY", "")
        except Exception:
            api_key = ""
        if not api_key:
            st.error("Add your Grok API key as XAI_API_KEY in Streamlit Secrets before generating.")
        else:
            prompt = f"""
Create an educational assignment using the details below.

Subject: {subject}
Topic/title: {topic or "Choose a suitable title"}
Academic level: {academic_level}
Required length: approximately {word_count} words
Language: {language}
Format: {answer_type}
Writing style: {tone}
Include examples: {include_examples}
Include references/suggested sources: {include_references}
Question and instructions:
{question}

Additional instructions:
{extra}

Requirements:
- Write original, clear, natural, student-friendly prose. Do not claim to be human or deliberately imitate a specific person.
- Answer the actual question directly and explain ideas in an understandable way.
- Use a suitable title, logical headings and subheadings, coherent paragraphs, and a conclusion where appropriate.
- Keep the answer close to the requested word count; do not pad with repetition.
- For mathematical/scientific questions, show formulas, define symbols, and explain calculations step by step using readable notation.
- Suggest where a graph, diagram, table or illustration would genuinely help. Never invent research findings, statistics, quotations, or references.
- If sources are uncertain, provide suggested source types or clearly mark references that need verification. Do not fabricate bibliographic details.
- Use Markdown headings (#, ##, ###), bullets and numbered steps where useful.
- Output only the assignment content, not commentary about these instructions.
"""
            with st.spinner("Grok is preparing the assignment..."):
               try:
                    client = OpenAI(
                        api_key=api_key,
                        base_url="https://api.groq.com/openai/v1",
                        timeout=30,
                    )
                    response = client.chat.completions.create(
                        model="openai/gpt-oss-120b",
                        messages=[
                            {"role": "system", "content": "You are a careful academic writing assistant."},
                            {"role": "user", "content": prompt},
                        ],
                        max_tokens=12000,
                    )
                    answer = response.choices[0].message.content.strip()
                    st.session_state["assignment_answer"] = answer
                    st.session_state["assignment_meta"] = {
                        "subject": subject,
                        "topic": topic,
                        "student": student,
                        "institution": institution,
                        "graph_input": graph_input,
                    }
                except Exception as e:
                    st.error(f"Generation failed: {e}") 

if "assignment_answer" in st.session_state:
    answer = st.session_state["assignment_answer"]
    meta = st.session_state["assignment_meta"]
    st.divider()
    st.subheader("Generated assignment")
    st.markdown(answer)
    st.info("Please review the answer, verify factual claims and references, and make sure it follows your teacher's instructions before submitting.")
    graph_rows = []
    for row in meta.get("graph_input", "").splitlines():
        try:
            label, value = row.rsplit(",", 1)
            graph_rows.append((label.strip(), float(value.strip())))
        except Exception:
            continue
    settings = {
        "font": font_name, "size": int(font_size), "heading": heading_color,
        "body": body_color, "alignment": alignment_choice, "line_spacing": line_spacing,
        "border": page_border, "cover": cover_page, "numbers": page_numbers
    }
    docx_file = make_docx(answer, meta["topic"] or meta["subject"] + " Assignment",
                          meta["subject"], meta["student"], meta["institution"],
                          settings, graph_rows if graph_rows else None)
    st.download_button(
        "⬇️ Download editable Word document (.docx)",
        data=docx_file,
        file_name="assignment.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        use_container_width=True
    )
    st.download_button(
        "⬇️ Download answer as text (.md)",
        data=answer,
        file_name="assignment.md",
        mime="text/markdown"
    )

st.caption("Tip: Keep your API key private. Never paste it into app.py or upload it to GitHub.")
