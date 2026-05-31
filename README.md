# 🤖 AI-Powered CV Screening System

**by Arkan Syafiq At'taqy**

[![Python](https://img.shields.io/badge/Python-3.11-blue)](https://python.org)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-red)](https://streamlit.io)
[![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek%20via%20OpenRouter-green)](https://openrouter.ai)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## Overview

AI-Powered CV Screening System is a personal portfolio project that automates candidate screening and ranking processes using AI/ML.

Built as a full end-to-end Proof of Concept to explore how modern LLMs, semantic embeddings, and adaptive scoring engines can be combined to assist HR teams — reducing manual effort while maintaining transparency and human oversight.

The system evaluates candidate resumes against a Job Description using:

- Automated document parsing (PDF & DOCX)
- LLM-based JD requirements extraction (DeepSeek via OpenRouter)
- LLM-based candidate profile extraction
- Semantic similarity matching via Sentence Transformers
- Adaptive weighted scoring engine
- Explainable recommendation generation with bias mitigation

---

## Demo

> Run locally — see [Run Locally](#run-locally) section below.
>
> Sample CVs and a sample Job Description are included in `CV Sample Test/` for immediate testing.

---

## Features

### Job Description Parsing
- LLM-based extraction of hard skills, soft skills, experience requirements, education level, and job titles
- Strict skill deduplication (compound phrases treated as one skill, e.g. "building codes and regulatory standards" → `building codes`)
- Canonical software name normalization (`SketchUp`, `AutoCAD`, `Revit`, etc.)
- Regex fallback when LLM is unavailable

### CV Processing
- PDF parsing via PyMuPDF
- DOCX parsing via python-docx
- Automatic text extraction

### Candidate Analysis
- LLM-based extraction: name, skills, education, experience, GPA, university, graduation status
- Job title relevance scoring against JD

### AI Matching Engine
- Sentence Transformer embeddings (`intfloat/e5-base-v2`)
- Semantic similarity scoring (cosine similarity)
- Adaptive weighted skill matching (tool skills weighted higher than domain/general skills)
- Experience scoring with partial credit and heavy penalty zone

### Decision Support
- Candidate ranking by final score
- Accept / Review / Reject classification
- Conditional ACCEPT for candidates below minimum experience (compensated by Master degree or high skill match)
- Human-readable recommendation with reason
- Below-minimum experience warning

### Export
- XLSX export (candidate ranking with all scores)

---

## System Architecture

```
JD Input (Text / PDF / DOCX)
        ↓
LLM JD Parser (DeepSeek via OpenRouter)
  → hard_skills, soft_skills, min_experience,
    education, job_titles, role_summary
        ↓
CV Upload (PDF / DOCX, multiple files)
        ↓
Document Parser (PyMuPDF / python-docx)
        ↓
LLM Candidate Profile Extractor (DeepSeek)
  → name, skills, education, experience,
    GPA, university, job_title_score
        ↓
┌─────────────────────────────────────────┐
│          Scoring Engine                 │
│                                         │
│  Skill Score    (35%) — adaptive weight │
│  Experience     (25%) — strict ramp     │
│  Semantic Sim.  (15%) — e5-base-v2      │
│  Education      (10%)                   │
│  Job Title      (10%)                   │
│  CV Formatting  ( 5%)                   │
└─────────────────────────────────────────┘
        ↓
Recommendation Engine
  → ACCEPT / ACCEPT (compensated) / REVIEW / REJECT
        ↓
Dashboard (Streamlit) & XLSX Export
```

---

## Scoring Formula

```
Final Score =
    skill_score      × 35
  + experience_score × 25
  + semantic_score   × 15
  + education_score  × 10
  + job_title_score  × 10
  + formatting_score ×  5
```

### Adaptive Skill Weighting

| Category | Example | Weight |
|---|---|---|
| Specific software/tool | AutoCAD, Revit, SketchUp | 25 |
| Domain/technical skill | technical drawing, 3D modeling | 15 |
| General skill | project management | 8 |

### Experience Scoring

| Candidate Experience | Score |
|---|---|
| ≥ minimum | 1.0 (100%) |
| ≥ 75% of minimum | Linear ramp 0.5 → 1.0 |
| < 75% of minimum | Heavy penalty zone 0.0 → 0.5 |

### Recommendation Rules

| Condition | Recommendation |
|---|---|
| Score ≥ ACCEPT threshold, meets min. exp. | ✅ ACCEPT |
| Score ≥ ACCEPT threshold, below min. exp., has Master or skill ≥ 70% | ✅ ACCEPT (exp. below min — compensated) |
| Score ≥ ACCEPT threshold, below min. exp., no compensation | ⚠️ REVIEW (below min. experience) |
| Score ≥ REVIEW threshold | ⚠️ REVIEW |
| Score < REVIEW threshold | ❌ REJECT |

---

## Semantic Similarity Model Evaluation

Seven models were benchmarked on the same CV/JD dataset to select the best accuracy-to-resource trade-off:

| Model | Final Score | Notes |
|---|---|---|
| `intfloat/e5-base-v2` ⭐ | 87.64 | **Best — used in production** |
| `intfloat/e5-large-v2` | 87.22 | Nearly identical, 3× RAM |
| `BAAI/bge-small-en-v1.5` | 84.70 | Lighter, lower accuracy |
| `BAAI/bge-large-en-v1.5` | 84.06 | Heavier, lower accuracy |
| `BAAI/bge-base-en-v1.5` | 83.58 | — |
| `sentence-transformers/all-MiniLM-L6-v2` | 81.46 | Lightest, lowest accuracy |
| `BAAI/bge-m3` | 82.38 | Multilingual overhead, not needed |

`intfloat/e5-base-v2` offers the best accuracy-to-resource ratio for this use case.

---

## Ethical Considerations

This system is designed as a **decision-support tool only** — not an automated hiring system.

Principles implemented:

- **Human-in-the-loop** — all final decisions remain with the recruiter
- **No automated hiring decisions**
- **Transparent scoring** — every score component is visible and explainable
- **Explainable recommendations** — matched/missing skills and reasoning shown per candidate
- **Bias minimization** — screening is name-blind; scoring is based on skills, experience, and education only

Personal attributes excluded from scoring:
- Gender, religion, ethnicity, marital status, age, photo

---

## Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/arkan-attaqy/ai-cv-screening.git
cd ai-cv-screening
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

Create a `.env` file in the project root:

```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
OPENROUTER_MODEL=deepseek/deepseek-v4-flash
```

Get a free API key at [openrouter.ai](https://openrouter.ai) — DeepSeek V4 Flash is very low cost.

### 4. Run

```bash
streamlit run app.py
```

Open: [http://localhost:8501](http://localhost:8501)

---

## Project Structure

```
.
├── app.py                  # Streamlit UI & main orchestration
├── services/
│   ├── parser.py           # PDF/DOCX text extraction
│   ├── extractor.py        # LLM-based candidate profile extraction
│   ├── jd_parser.py        # LLM-based JD requirements extraction
│   ├── matcher.py          # Semantic similarity (Sentence Transformers)
│   ├── scorer.py           # Scoring engine (adaptive weighted)
│   ├── llm.py              # OpenRouter API client
│   └── settings.py         # Default thresholds and skill list
├── CV Sample Test/         # Sample CVs and JD for testing
├── prompts/                # LLM prompt templates
├── requirements.txt
├── .env.example            # Environment variable template
└── README.md
```

---

## Tech Stack

| Component | Technology |
|---|---|
| UI | Streamlit |
| PDF Parsing | PyMuPDF (fitz) |
| DOCX Parsing | python-docx |
| LLM (JD & CV extraction) | DeepSeek V4 Flash via OpenRouter |
| Semantic Matching | intfloat/e5-base-v2 (Sentence Transformers) |
| Similarity Metric | Cosine Similarity (scikit-learn) |
| Data Processing | Pandas |
| Export | openpyxl (XLSX) |

---

## Future Enhancements

- [ ] FAISS Vector Search for large-scale CV databases
- [ ] PostgreSQL candidate database with persistent storage
- [ ] FastAPI REST API (decouple backend from UI)
- [ ] Job portal integration (LinkedIn, JobStreet, Glints scraper)
- [ ] Docker deployment
- [ ] Airflow pipeline orchestration
- [ ] CV anonymization pipeline (auto-redact name/photo before scoring)
- [ ] Multi-language support (Bahasa Indonesia CV parsing improvement)
- [ ] LLM upgrade path: GPT-4o / Claude Sonnet for higher extraction accuracy
- [ ] Reranker layer: Cohere Rerank for improved semantic precision

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Author

**Arkan Syafiq At'taqy**
📧 arkanattaqy09@gmail.com
🔗 [linkedin.com/in/arkan-attaqy](https://linkedin.com/in/arkan-attaqy)
🌐 [Portfolio](https://your-portfolio-link.com)
