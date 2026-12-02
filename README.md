# Eagle Trans AI Knowledge Assistant
**Germany Export Operations — Proof of Concept**
*Summer Internship · June–July 2026 · Xenage Solutions Pvt. Ltd., Pune*

---

## What Problem Does This Solve?

Every day, before any task begins, someone on the team is searching for information first.

- A customer sends "1x 40HC Hamburg to Mundra" — team needs to check which loading yard and transporter was used last time → opens Outlook, filters Excel
- A new joinee needs to submit VGM → scrolls through SOP PDF page by page or interrupts a senior colleague
- Someone needs free days for Hamburg CTA terminal → searches an internal list that does not exist on Google

The information always existed. Finding it took time.

This assistant makes all of that searchable in plain English. You type a question. It searches the internal documents. It gives you the answer with the exact source cited — file, page, sheet, row.

---

## How It Works — Simple Flow

```
                ┌──────────────────────────────────┐
                │      PHASE 1 — SETUP (Once)      │
                └──────────────────────────────────┘

   GermanySOP.pdf                Germany_Dummy_Data.xlsx
        │                                 │
        └──────────────┬──────────────────┘
                       │
                       ▼
           Each PDF page → one chunk
           Each Excel row → one sentence
                       │
                       ▼
        all-MiniLM-L6-v2 converts each chunk
        into 384 numbers (a vector embedding)
                       │
                       ▼
        All vectors held in memory —
        no database, no disk storage
                       │
                 Knowledge base ready ✓

            ┌──────────────────────────────────┐
            │    PHASE 2 — EVERY QUESTION      │
            └──────────────────────────────────┘

  Employee types: "Which loading yard for Tata Steel?"
                       │
                       ▼
        all-MiniLM-L6-v2 converts question
        into the same 384-number format
                       │
                       ▼
        Cosine similarity finds
        the top 5 most matching chunks
                       │
                       ▼
        Chunks + question sent to
        qwen/qwen3.8-27b via Groq API
                       │
                       ▼
        Answer written from document
        content only — never guesses
                       │
                       ▼
        Answer shown in Streamlit browser
        with exact source: file + page/row
```

---

## What It Reads

| File | Type | Contents |
|------|------|----------|
| GermanySOP.pdf | PDF — 9 pages | Booking in SCOPE, VGM submission, customs rules per port, country restrictions, Annex VII checklist |
| Germany_Dummy_Data.xlsx — Sheet 1 | Excel | Customer transporter and loading yard preferences *(synthetic data, not real)* |
| Germany_Dummy_Data.xlsx — Sheet 2 | Excel | Port free day records for Hamburg, Bremerhaven, Rotterdam, Duisburg *(synthetic data, not real)* |

---

## Tech Stack

| Tool | Version | Role | Simple Analogy |
|------|---------|------|----------------|
| Python | 3.11 | Core language | The engine |
| Streamlit | 1.38.0 | Chat interface in the browser | The front desk |
| PyMuPDF (fitz) | 1.24.9 | Reads PDF files page by page | PDF reader |
| pandas + openpyxl | 2.0+ / 3.1.5 | Reads Excel rows | Excel reader |
| sentence-transformers | 3.0.1 | Converts text to 384-dim vectors for search | Translates words into numbers computers understand |
| scikit-learn | 1.3+ | Cosine similarity search over vectors | Finds the closest match |
| Groq API | 0.9+ | Runs the language model in the cloud | The librarian who reads and writes the answer |
| qwen/qwen3.8-27b | via Groq | Language model that generates answers | The brain |

No LangChain. No vector database. No complex setup.

---

## RAG Type Used

This project uses **Naive RAG** — the simplest and most appropriate type for this use case.

| Type | What it does | When to use |
|------|-------------|-------------|
| **Naive RAG ← this project** | Load → Embed → Retrieve → Answer | Clean, small, structured documents |
| Advanced RAG | Adds query rewriting, re-ranking | Large, messy, diverse document sets |
| Modular RAG | Fully custom pipeline, swappable components | Enterprise production systems |

**Why Naive RAG here:** The Germany SOP is a clean 9-page PDF. The Excel files are structured rows. There is no ambiguity that would require query rewriting or re-ranking. Naive RAG answers correctly and is simple enough to understand, debug, and maintain.

---

## Technical Choices Explained

### Chunking — One Page / One Row

Each PDF page becomes one chunk. Each Excel row is converted into one readable sentence. This is simpler than fixed-size token chunking and works well because SOP pages are self-contained procedure steps and Excel rows are already atomic facts.

### Embedding — all-MiniLM-L6-v2

Converts text into 384 numbers representing its meaning. Similar meaning = similar numbers = found together during search. Chosen because it is free, runs fully offline (downloaded once, ~90MB), and produces good quality embeddings for English operational text. No Ollama required.

### Similarity Search — Cosine Similarity

Measures the angle between two vectors to find similar meaning — regardless of text length. Standard choice for semantic text search. Implemented with scikit-learn, no database needed.

### Top K = 5

Retrieves the 5 most similar chunks before generating an answer. Right-sized for a 9-page SOP plus two small Excel sheets.

### Language Model — qwen/qwen3.8-27b via Groq

Groq provides very fast inference (1 to 3 seconds) on open-source models via a free API. The model reads the retrieved chunks and writes a clear, natural language answer based only on that content. It never searches the internet.

---

## Project Structure

```
eagle_trans_chatbot/
│
├── app.py                      ← Entire application in one file
├── requirements.txt            ← 8 dependencies
├── eagle_logo.png              ← Eagle Trans logo (page icon)
├── README.md                   ← This file
│
├── data/
│   ├── GermanySOP.pdf          ← 9-page SOP (place here before running)
│   └── Germany_Dummy_Data.xlsx ← 2 sheets of synthetic data (place here)
│
└── .streamlit/
    ├── config.toml             ← Theme: Eagle Trans blue colour scheme
    └── secrets.toml            ← Groq API key (never commit this file)
```

---

## Setup Instructions (Windows)

### Prerequisites

- Windows 10 or 11
- Python 3.11 — download from python.org (tick "Add to PATH" on install)
- Free Groq API key — sign up at [console.groq.com](https://console.groq.com)

### Step 1 — Get the project files

**Option A — Download ZIP**
1. Click the green **Code** button on this page
2. Click **Download ZIP**
3. Extract the folder to your preferred location

**Option B — Clone with Git**
```
git clone https://github.com/komalvinayak/eagle-trans-chatbot.git
cd eagle-trans-chatbot
```

### Step 2 — Create virtual environment

Navigate to the project folder in PowerShell, then run:

```
py -3.11 -m venv venv
venv\Scripts\activate
```

You will see `(venv)` at the start of your prompt.

### Step 3 — Install dependencies

```
pip install -r requirements.txt
```

Takes 3 to 5 minutes. The sentence-transformers model (~90 MB) downloads automatically on first run. Wait until the prompt returns.

### Step 4 — Add your Groq API key

Open `.streamlit/secrets.toml` and add your key:

```toml
GROQ_API_KEY = "gsk_your_key_here"
```

Get a free key at [console.groq.com](https://console.groq.com) — takes 2 minutes.

### Step 5 — Add the data files

Place your files in the `data/` folder:

```
data/GermanySOP.pdf
data/Germany_Dummy_Data.xlsx
```

### Step 6 — Launch the app

```
streamlit run app.py
```

Browser opens automatically at http://localhost:8501

The knowledge base builds automatically on first launch (about 15 seconds). It is cached — subsequent launches are instant.

---

## Example Questions to Ask

**From the Germany SOP (real document):**
```
How do I submit VGM in SCOPE?
What documents are required for scrap cargo?
Is scrap cargo allowed to UAE?
What is the customs deadline for Germany loading?
What needs to be done after VGM is submitted?
Customs rule for Hamburg port?
```

**From customer data (synthetic):**
```
Which loading yard does Tata Steel prefer?
What is the preferred transporter for Bosch India?
What is the secondary transporter for Siemens India?
What loading type does Reliance Industries use?
```

**From port records (synthetic):**
```
Free days at Bremerhaven NTB terminal?
Container deadline at Rotterdam RWG?
Free days at Duisburg terminal?
Free days at Hamburg CTA?
```

---

## Business Value

### Why This Matters

| Without the Assistant | With the Assistant |
|-----------------------|--------------------|
| Open Outlook, search by customer, filter Excel to find loading yard | Type question, get answer in 2 seconds with source |
| Scroll through 9-page SOP to find VGM steps | Ask "how to submit VGM in SCOPE", get step-by-step answer |
| Ask senior colleague who stops their work | New joinee asks assistant independently |
| Check Google for terminal free days (information is internal only) | Type question, answer from internal list |
| Look up compliance rule for each country per shipment | Ask "is scrap allowed to UAE", get answer from SOP |

### Soft Benefits (More Important Than Time Savings)

- **Knowledge stays in the company** — when an experienced employee leaves, what they know stays accessible
- **Consistent answers** — everyone reads from the same approved SOP, not from memory or personal notebooks
- **Faster onboarding** — new joiners become independent sooner without interrupting senior staff
- **Process compliance** — answers come from approved documents, not from memory or informal advice
- **Scales as team grows** — same architecture works for UK, Canada, US teams with their local SOPs
- **Reveals unclear SOPs** — frequently asked questions show which processes are undocumented or unclear

---

## Pros and Cons

### Pros

| What works well | Why |
|-----------------|-----|
| Answers are always sourced | Every answer shows exact file, page, sheet, row — fully verifiable |
| No external database | Vectors kept in memory — zero infrastructure to set up or maintain |
| Free to run | Open-source stack — zero licensing cost |
| Works on any laptop | No GPU needed; embedding model is 90 MB |
| Fast with Groq | 1 to 3 seconds per answer |
| Easy to add new documents | Drop a file in the `data/` folder, restart the app |
| No training required | Employees just type questions naturally |

### Cons and Current Limitations

| Limitation | Detail | Possible fix |
|------------|--------|--------------|
| Groq sends data externally | Question and retrieved chunks go to Groq's server | Switch embedding + LLM to local Ollama for air-gapped deployment |
| Dummy data only | No real Eagle Trans customer data was used | Run pilot with real SCOPE export data |
| Single user | Not built for multiple employees simultaneously | Deploy on a server with proper web hosting |
| In-memory knowledge base | Rebuilds on every restart (15 seconds) | Persist embeddings to disk with numpy or ChromaDB |
| No SCOPE integration | Reads exported documents, not live SCOPE data | SCOPE API integration in Phase 2 |
| Groq model deprecations | Groq deprecates models frequently | Monitor Groq deprecation page, update `GROQ_MODEL` in `app.py` |

---

## Known Issues and Fixes

### Groq model decommissioned error

Groq deprecates models regularly. If you see:

```
model has been decommissioned and is no longer supported
```

Go to [console.groq.com/playground](https://console.groq.com/playground), open the model dropdown, note which models are listed, and update `app.py`:

```python
GROQ_MODEL = "qwen/qwen3.8-27b"   # or whatever is currently active
```

### API key security

The API key is stored in `.streamlit/secrets.toml`. This file is listed in `.gitignore` and must never be committed to GitHub. If you accidentally push it, rotate the key immediately at [console.groq.com](https://console.groq.com).

---

## Future Scope

| Phase | What | How |
|-------|------|-----|
| Phase 2 | Connect to real SCOPE export data | SCOPE export CSV loaded nightly via scheduled task |
| Phase 2 | Persist knowledge base to disk | Save embeddings with numpy so restart is instant |
| Phase 3 | Deploy for full Germany team | Server inside office network, Nginx, HTTPS |
| Phase 3 | European teams (Belgium, Netherlands) | Same code, different knowledge base per region |
| Phase 4 | UK / Canada / US offices | Country-specific knowledge bases |
| Future | Upgrade to Advanced RAG | Add query rewriting and re-ranking for larger document sets |
| Future | Teams / WhatsApp integration | Wrap query engine as API, connect to Teams bot |
| Future | Fully offline / air-gapped version | Replace Groq with local Ollama (Llama 3 or Mistral) |

---

## Production Deployment (On-Premise)

For real company deployment where data must never leave the company:

1. Buy one server with Nvidia RTX 4090 GPU — approximately Rs 1,75,000 one-time cost
2. Install Ollama and pull `llama3.1:8b` (fast, fits in 24 GB VRAM)
3. Replace `Groq` client in `app.py` with `ollama` client
4. Run Streamlit with `--server.address 0.0.0.0` so the whole network can access it
5. Use Nginx or Cloudflare Tunnel to give it a proper internal URL

All documents, all embeddings, all queries — everything stays inside the company network.

Monthly cost after that: electricity only — approximately Rs 2,000 to 3,000.

---

## Built By

**Komal Rani**
MBA Business Analytics — Akal University, Talwandi Sabo
Summer Intern — Germany Export Operations
Xenage Solutions Pvt. Ltd. (Eagle Inbrit Group), Pune
June – July 2026

GitHub: [@komalvinayak](https://github.com/komalvinayak)

---

## License

Built during an internship at Xenage Solutions Pvt. Ltd. (Eagle Inbrit Group). Shared for educational purposes. Internal company documents, SOPs, and real customer data are not included in this repository.
