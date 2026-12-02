# =============================================================================
# Eagle Trans AI Knowledge Assistant
# Germany Export Operations — RAG Chatbot
# Built by: Komal Rani, Summer Intern 2026
# =============================================================================
# HOW IT WORKS (simple version):
#   1. On startup, read every page of the PDF + every row of Excel
#   2. Turn each piece of text into 384 numbers (an "embedding")
#   3. When user asks a question, find the 5 most similar pieces
#   4. Send those 5 pieces + the question to Groq AI → get answer
# =============================================================================

import os
from pypdf import PdfReader           # reads PDF files
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from groq import Groq

# =============================================================================
# CONSTANTS — change these if you switch models or file paths
# =============================================================================

GROQ_MODEL  = "qwen/qwen3.8-27b"
EMBED_MODEL = "all-MiniLM-L6-v2"
TOP_K       = 5                                          # top chunks to retrieve
PDF_PATH    = os.path.join("data", "GermanySOP.pdf")
EXCEL_PATH  = os.path.join("data", "Germany_Dummy_Data.xlsx")

# =============================================================================
# STEP 1 — LOAD DOCUMENTS
# =============================================================================

def load_pdf():
    """Read GermanySOP.pdf page by page. Each page becomes one chunk."""
    chunks = []
    reader = PdfReader(PDF_PATH)
    for page_num, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
        if len(text) < 20:           # skip blank / nearly blank pages
            continue
        chunks.append({
            "text":   text,
            "source": "GermanySOP.pdf",
            "detail": f"page {page_num + 1}"
        })
    return chunks


def load_excel():
    """Read 2 sheets from Germany_Dummy_Data.xlsx.
    Each row becomes one readable sentence (chunk)."""
    chunks = []

    # --- Sheet 1: Customer Preferences ---
    df2 = pd.read_excel(EXCEL_PATH, sheet_name="Customer_Preferences")
    df2 = df2.fillna("N/A")
    for idx, row in df2.iterrows():
        text = (
            f"Customer: {row.get('Customer', 'N/A')} | "
            f"Preferred Loading Yard: {row.get('Preferred Loading Yard', 'N/A')}, "
            f"{row.get('Location', 'N/A')} | "
            f"Preferred Transporter: {row.get('Preferred Transporter', 'N/A')} | "
            f"Loading Type: {row.get('Loading Type', 'N/A')} | "
            f"Notes: {row.get('Notes', 'N/A')}"
        )
        chunks.append({
            "text":   text,
            "source": "Germany_Dummy_Data.xlsx",
            "detail": f"sheet 'Customer_Preferences', row {idx + 2}"
        })

    # --- Sheet 2: POL Free Days ---
    df3 = pd.read_excel(EXCEL_PATH, sheet_name="Germany_POL_Free_Days")
    df3 = df3.fillna("N/A")
    for idx, row in df3.iterrows():
        text = (
            f"Port: {row.get('POL', 'N/A')} | "
            f"Terminal: {row.get('Terminal', 'N/A')} | "
            f"Free Days: {row.get('Free Days', 'N/A')} | "
            f"Container must arrive {row.get('Container Delivery Before Closing', 'N/A')} "
            f"days before closing"
        )
        chunks.append({
            "text":   text,
            "source": "Germany_Dummy_Data.xlsx",
            "detail": f"sheet 'Germany_POL_Free_Days', row {idx + 2}"
        })

    return chunks

# =============================================================================
# STEP 2 — BUILD KNOWLEDGE BASE (runs once, cached in memory)
# =============================================================================

@st.cache_resource(show_spinner="Loading knowledge base...")
def build_knowledge_base():
    """Load all documents and compute embeddings. Cached — runs only once."""
    all_docs   = load_pdf() + load_excel()
    texts      = [d["text"] for d in all_docs]
    model      = SentenceTransformer(EMBED_MODEL)
    embeddings = model.encode(texts, show_progress_bar=False)   # shape: (n, 384)
    return all_docs, embeddings, model

# =============================================================================
# STEP 3 — RETRIEVE: find the most relevant chunks for a question
# =============================================================================

def retrieve(question, all_docs, embeddings, model):
    """Convert question to embedding, find TOP_K most similar chunks."""
    q_vec    = model.encode([question])
    scores   = cosine_similarity(q_vec, embeddings)[0]
    top_idx  = np.argsort(scores)[::-1][:TOP_K]
    return [all_docs[i] for i in top_idx]

# =============================================================================
# STEP 4 — ANSWER: send context + question to Groq, get plain English answer
# =============================================================================

def get_answer(question, docs, api_key):
    """Build context from retrieved chunks and call Groq API."""

    # Build the context block — each chunk labelled with its source
    context_parts = []
    for doc in docs:
        context_parts.append(
            f"[{doc['source']} - {doc['detail']}]\n{doc['text']}"
        )
    context = "\n\n---\n\n".join(context_parts)

    # System prompt — instructs AI to stay within the documents
    system_prompt = (
        "You are an internal assistant for the Eagle Trans Europe "
        "Germany export operations team. Answer using ONLY the context "
        "provided. Always state the source document and page or sheet. "
        "If the answer is not in the context, say: "
        "'I could not find this in the internal documents.'"
    )

    # Call Groq
    client   = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user",   "content": f"Context:\n{context}\n\nQuestion: {question}"}
        ],
        temperature=0.1,
        max_tokens=500
    )
    answer = response.choices[0].message.content

    # Deduplicate source labels
    seen    = set()
    sources = []
    for d in docs:
        label = f"{d['source']} - {d['detail']}"
        if label not in seen:
            seen.add(label)
            sources.append(label)

    return answer, sources

# =============================================================================
# STREAMLIT UI
# =============================================================================

_logo = Image.open("eagle_logo.png")
st.set_page_config(
    page_title="Eagle Trans AI Assistant",
    page_icon=_logo,
    layout="wide"
)

# Read API key from secrets.toml or env variable
api_key = st.secrets.get("GROQ_API_KEY", "") or os.environ.get("GROQ_API_KEY", "")

# --- Custom CSS ---
st.markdown("""
<style>
/* Page background */
.stApp { background-color: #F5F7FA; }

/* Title */
h1 {
    color: #0D2137;
    border-bottom: 3px solid #1B6CA8;
    padding-bottom: 10px;
}

/* Section headings */
h5 { color: #1B6CA8; margin-top: 0.5rem; }

/* Expander header */
details summary {
    background-color: #1B6CA8 !important;
    color: white !important;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: 600;
}

/* Columns card style */
div[data-testid="column"] {
    background-color: #FFFFFF;
    border: 1px solid #D0DCE8;
    border-radius: 10px;
    padding: 20px;
}

/* Info box */
div[data-testid="stInfo"] {
    background-color: #D6E8F7;
    border-left: 4px solid #1B6CA8;
    color: #0D2137;
}

/* User question bubble — green */
div[data-testid="stChatMessage"][data-role="user"] {
    background-color: #EAF7ED;
    border-left: 4px solid #2D9B4F;
    border-radius: 8px;
    padding: 6px 10px;
}

/* AI answer bubble — light blue */
div[data-testid="stChatMessage"][data-role="assistant"] {
    background-color: #D6E8F7;
    border-left: 4px solid #1B6CA8;
    border-radius: 8px;
    padding: 6px 10px;
}

/* Divider color */
hr { border-color: #1B6CA8; opacity: 0.3; }

/* Chat input text field */
div[data-testid="stChatInput"] textarea {
    color: #0D2137;
    font-size: 16px;
}

/* Chat input send button */
div[data-testid="stChatInput"] button {
    background-color: #1B6CA8 !important;
    color: white !important;
}

/* Quick question buttons */
div.stButton > button {
    background-color: #EAF2FB;
    color: #0D2137;
    border: 1px solid #1B6CA8;
    border-radius: 20px;
    padding: 4px 14px;
    font-size: 13px;
    font-weight: 500;
    width: 100%;
    text-align: left;
    transition: all 0.2s;
}
div.stButton > button:hover {
    background-color: #1B6CA8;
    color: white;
    border-color: #1B6CA8;
}


</style>
""", unsafe_allow_html=True)


# --- Main page ---
st.title("Eagle Trans - Germany Export Operations AI Assistant")
st.markdown(
    "_Chatbot created only for learning purpose during internship with "
    "Xenage Solutions Pvt Ltd, Pune, June-July 2026_"
)
st.markdown(
    "Type a question and get an instant answer from your internal documents. "
    "Every answer includes the exact source so you know where it came from."
)
# --- Row 1: Documents Loaded ---
st.markdown("**Documents Loaded**")
d1, d2 = st.columns(2)
with d1:
    st.markdown(
        '<div style="background:#EAF2FB;border-radius:10px;padding:14px 16px;">'
        '<b>📄 GermanySOP.pdf</b> <span style="color:#555;font-size:13px;">(Real document)</span><br>'
        '<span style="font-size:13px;">Booking creation in SCOPE, VGM submission, customs rules per port, '
        'country restrictions and Annex VII checklist.</span></div>',
        unsafe_allow_html=True
    )
    with open(PDF_PATH, "rb") as f:
        st.download_button(
            label="⬇ Download GermanySOP.pdf",
            data=f,
            file_name="GermanySOP.pdf",
            mime="application/pdf",
            use_container_width=True
        )
with d2:
    st.markdown(
        '<div style="background:#EAF2FB;border-radius:10px;padding:14px 16px;">'
        '<b>📊 Germany_Dummy_Data.xlsx</b> <span style="color:#555;font-size:13px;">(Synthetic data, not real)</span><br>'
        '<span style="font-size:13px;">Customer transporter and loading yard preferences. '
        'Port free day records for Hamburg, Bremerhaven, Rotterdam and Duisburg.</span></div>',
        unsafe_allow_html=True
    )
    with open(EXCEL_PATH, "rb") as f:
        st.download_button(
            label="⬇ Download Germany_Dummy_Data.xlsx",
            data=f,
            file_name="Germany_Dummy_Data.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )

st.markdown("<br>", unsafe_allow_html=True)

# --- Row 2: Sample Questions ---
st.markdown("**Sample Questions You Can Ask**")
q1, q2, q3 = st.columns(3)

sop_qs      = ["How do I submit VGM in SCOPE?", "Customs rule for Hamburg port?", "Is scrap allowed to UAE?", "Documents for scrap cargo?"]
customer_qs = ["Preferred loading yard for Tata Steel?", "Transporter for Bosch India?", "Loading type for Reliance Industries?"]
port_qs     = ["Free days at Bremerhaven NTB?", "Container deadline at Rotterdam RWG?", "Free days at Duisburg terminal?", "Free days at Hamburg CTA?"]

with q1:
    st.markdown("**From the SOP** *(real document)*")
    for q in sop_qs:
        if st.button(q, key=f"sop_{q}"):
            st.session_state["quick_q"] = q
            st.rerun()

with q2:
    st.markdown("**From customer data** *(synthetic, not real)*")
    for q in customer_qs:
        if st.button(q, key=f"cust_{q}"):
            st.session_state["quick_q"] = q
            st.rerun()

with q3:
    st.markdown("**From port records** *(synthetic, not real)*")
    for q in port_qs:
        if st.button(q, key=f"port_{q}"):
            st.session_state["quick_q"] = q
            st.rerun()

st.session_state.setdefault("quick_q", None)
if "history" not in st.session_state:
    st.session_state["history"] = [{
        "role": "assistant",
        "content": "Hello! I am the Eagle Trans AI Assistant for Germany Export Operations. Ask me anything about SOP procedures, customer loading yards, preferred transporters, or port free days. I will find the answer from the internal documents and show you the exact source.",
        "sources": []
    }]

if not api_key:
    st.info("Groq API key not found. Add it to .streamlit/secrets.toml to begin.")
    st.stop()

all_docs, embeddings, model = build_knowledge_base()

st.markdown("##### Ask me anything")

# --- Chat history ---
for msg in st.session_state["history"]:
    avatar = "🧑‍💼" if msg["role"] == "user" else "🤖"
    with st.chat_message(msg["role"], avatar=avatar):
        st.write(msg["content"])
        if msg["role"] == "assistant" and msg.get("sources"):
            with st.expander("Sources"):
                for s in msg["sources"]:
                    st.write(f"• {s}")

# --- Chat input ---
question = st.chat_input("Ask about SOP procedures, loading yards, transporters or port free days...")

GREETINGS = {"hi", "hello", "hey", "hlo", "hii", "good morning", "good afternoon", "good evening"}

if not question and st.session_state.get("quick_q"):
    question = st.session_state.pop("quick_q")

if question:
    st.session_state["history"].append({"role": "user", "content": question})
    with st.chat_message("user", avatar="🧑‍💼"):
        st.write(question)

    if question.strip().lower() in GREETINGS:
        answer  = "Hello! I am the Eagle Trans AI Assistant for Germany Export Operations. Ask me anything about customer preferences, loading yards, transporters, free days at ports, or SOP procedures."
        sources = []
        with st.chat_message("assistant", avatar="🤖"):
            st.write(answer)
    else:
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Searching internal documents..."):
                docs            = retrieve(question, all_docs, embeddings, model)
                answer, sources = get_answer(question, docs, api_key)
            st.write(answer)
            if sources:
                with st.expander("Sources"):
                    for s in sources:
                        st.write(f"• {s}")

    st.session_state["history"].append({
        "role":    "assistant",
        "content": answer,
        "sources": sources
    })
    # Anchor element placed right after the answer — scrollIntoView targets it directly
    st.session_state["scroll_count"] = st.session_state.get("scroll_count", 0) + 1
    anchor_id = f"chat-bottom-{st.session_state['scroll_count']}"
    st.markdown(f'<div id="{anchor_id}"></div>', unsafe_allow_html=True)
    components.html(
        f"""<script>
        /* scroll#{st.session_state['scroll_count']} */
        function scrollToAnchor() {{
            var el = window.parent.document.getElementById('{anchor_id}');
            if (el) {{
                el.scrollIntoView({{behavior: 'smooth', block: 'end'}});
                return true;
            }}
            return false;
        }}
        setTimeout(function() {{
            if (!scrollToAnchor()) setTimeout(scrollToAnchor, 500);
        }}, 200);
        setTimeout(scrollToAnchor, 1000);
        setTimeout(scrollToAnchor, 2500);
        </script>""",
        height=0
    )

# --- Tag chat bubbles with data-role + floating arrow button ---
components.html("""
<script>
(function() {
    var P = window.parent.document;

    /* ---- 1. Colour the chat bubbles ---- */
    function tagMessages() {
        P.querySelectorAll('[data-testid="stChatMessage"]').forEach(function(el) {
            var txt = el.textContent || '';
            /* 🧑 appears inside 🧑‍💼; 🤖 is U+1F916 */
            if (txt.indexOf('🧑') !== -1) {
                el.setAttribute('data-role', 'user');
            } else if (txt.indexOf('🤖') !== -1) {
                el.setAttribute('data-role', 'assistant');
            }
        });
    }
    tagMessages();
    setTimeout(tagMessages, 300);
    setTimeout(tagMessages, 900);
    new MutationObserver(tagMessages).observe(P.body, {childList:true, subtree:true});

    /* ---- 2. Floating ↓ arrow button — centred at bottom like ChatGPT ---- */
    var existing = P.getElementById('et-scroll-btn');
    if (existing) existing.remove();   // remove stale one on rerun

    var btn = P.createElement('button');
    btn.id = 'et-scroll-btn';
    btn.title = 'Scroll to latest answer';
    btn.innerHTML = '&#8595;';
    btn.style.cssText = [
        'position:fixed',
        'bottom:100px',
        'left:50%',
        'transform:translateX(-50%)',
        'width:48px','height:48px','border-radius:50%',
        'background:#1B6CA8','color:white',
        'border:2px solid #ffffff',
        'font-size:26px','line-height:46px','text-align:center',
        'cursor:pointer','display:none','z-index:2147483647',
        'box-shadow:0 4px 16px rgba(0,0,0,0.35)',
        'transition:opacity 0.2s'
    ].join(';');

    var SELECTORS = [
        '#stMain',
        '[data-testid="stAppScrollToBottomContainer"]',
        'main.stMain',
        'section.main',
        '.main'
    ];
    var main = null;
    for (var i = 0; i < SELECTORS.length; i++) {
        main = P.querySelector(SELECTORS[i]);
        if (main) break;
    }
    if (!main) return;

    P.body.appendChild(btn);

    function updateBtn() {
        var dist = main.scrollHeight - main.scrollTop - main.clientHeight;
        btn.style.display = dist > 150 ? 'flex' : 'none';
        btn.style.alignItems = 'center';
        btn.style.justifyContent = 'center';
    }

    btn.addEventListener('click', function() {
        var anchor = P.querySelector('[id^="chat-bottom-"]');
        if (anchor) anchor.scrollIntoView({behavior:'smooth', block:'end'});
        else main.scrollTo({top: main.scrollHeight, behavior:'smooth'});
    });
    main.addEventListener('scroll', updateBtn);

    setTimeout(updateBtn, 400);
    setTimeout(updateBtn, 1000);
})();
</script>
""", height=0)
