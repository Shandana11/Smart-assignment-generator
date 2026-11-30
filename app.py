import os
import streamlit as st
from openai import OpenAI

st.set_page_config(page_title="Smart Assignment Generator", layout="wide")

st.title("Smart Assignment Generator")
st.caption("Generate structured assignments and optional charts using Groq (`openai/gpt-oss-120b`).")

# Load GROQ_API_KEY from Streamlit Secrets first, then environment variables
api_key = ""
try:
    if "GROQ_API_KEY" in st.secrets:
        api_key = str(st.secrets["GROQ_API_KEY"]).strip()
except Exception:
    api_key = ""

if not api_key:
    api_key = os.getenv("GROQ_API_KEY", "").strip()

with st.sidebar:
    st.header("Configuration")
    if not api_key:
        entered_key = st.text_input("Groq API Key", type="password", help="Or set GROQ_API_KEY in Streamlit Secrets.")
        if entered_key:
            api_key = entered_key.strip()
    else:
        st.success("GROQ_API_KEY loaded from secrets.")

col1, col2 = st.columns(2)
with col1:
    student = st.text_input("Student Name (optional)")
    subject = st.text_input("Subject", placeholder="e.g., Economics, Biology, Computer Science")
with col2:
    institution = st.text_input("Institution / Class (optional)")
    topic = st.text_input("Assignment Topic / Question", placeholder="e.g., Explain supply and demand with real examples")

prompt_details = st.text_area(
    "Additional Instructions (optional)",
    height=120,
    placeholder="Word count, tone, headings needed, or specific points to cover...",
)

graph_input = st.text_area(
    "Optional Chart Data (one `label, number` per line)",
    height=100,
    placeholder="2022, 45\n2023, 60\n2024, 78",
)

generate_clicked = st.button("Generate assignment", type="primary")

if generate_clicked:
    if not api_key:
        st.error("Missing GROQ_API_KEY. Add it to Streamlit Cloud Secrets or enter it in the sidebar.")
    elif not topic.strip() and not subject.strip():
        st.error("Please enter a subject or assignment topic first.")
    else:
        full_prompt = (
            f"Student: {student.strip() or 'Not specified'}\n"
            f"Institution: {institution.strip() or 'Not specified'}\n"
            f"Subject: {subject.strip() or 'General'}\n"
            f"Topic / Question: {topic.strip()}\n"
            f"Extra Instructions: {prompt_details.strip() or 'Provide a clear, well-structured assignment with headings and key takeaways.'}"
        )

        try:
            client = OpenAI(
                api_key=api_key,
                base_url="https://api.groq.com/openai/v1",
                timeout=30,
            )
            response = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a careful academic writing assistant. Produce clear, accurate, well-structured work.",
                    },
                    {
                        "role": "user",
                        "content": full_prompt,
                    },
                ],
                max_tokens=12000,
            )
            answer = (response.choices[0].message.content or "").strip()
            st.session_state["assignment_answer"] = answer
            st.session_state["assignment_meta"] = {
                "subject": subject.strip(),
                "topic": topic.strip(),
                "student": student.strip(),
                "institution": institution.strip(),
                "graph_input": graph_input,
            }
        except Exception as e:
            st.error(f"Generation failed: {e}")

if "assignment_answer" in st.session_state:
    answer = st.session_state["assignment_answer"]
    meta = st.session_state.get("assignment_meta", {})

    st.divider()
    st.subheader("Generated assignment")

    header_bits = []
    if meta.get("student"):
        header_bits.append(f"**Student:** {meta['student']}")
    if meta.get("institution"):
        header_bits.append(f"**Institution:** {meta['institution']}")
    if meta.get("subject"):
        header_bits.append(f"**Subject:** {meta['subject']}")
    if meta.get("topic"):
        header_bits.append(f"**Topic:** {meta['topic']}")
    if header_bits:
        st.markdown(" | ".join(header_bits))

    st.markdown(answer)

    st.info(
        "Please review the answer, verify factual claims and references, and make sure it follows your assignment guidelines."
    )

    graph_rows = []
    for row in meta.get("graph_input", "").splitlines():
        if not row.strip():
            continue
        try:
            label, value = row.rsplit(",", 1)
            graph_rows.append((label.strip(), float(value.strip())))
        except ValueError:
            st.warning(f"Skipped invalid chart row: `{row}` (expected `label, number`).")

    if graph_rows:
        st.subheader("Chart")
        chart_data = {label: val for label, val in graph_rows}
        st.bar_chart(chart_data)
