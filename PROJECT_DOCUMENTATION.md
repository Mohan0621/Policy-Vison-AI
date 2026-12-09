# PolicyVision AI — Complete Technical Documentation

**Project Name:** PolicyVision AI — Document-Grounded Multimodal Generative Explainer Agent  
**Domain:** Generative AI, Multimodal AI, Hybrid RAG (Retrieval-Augmented Generation), BFSI / InsurTech  
**Version:** 1.0.0  

---

## Table of Contents

1. [Project Overview](#section-1-project-overview)
2. [Problem Statement and Proposed Solution](#section-2-problem-statement-and-proposed-solution)
3. [Complete Technology Stack](#section-3-complete-technology-stack)
4. [Complete System Architecture](#section-4-complete-system-architecture)
5. [PDF Upload and Document Processing Pipeline](#section-5-pdf-upload-and-document-processing-pipeline)
6. [Hybrid RAG Architecture](#section-6-hybrid-rag-architecture)
7. [LLM Processing and Policy Understanding](#section-7-llm-processing-and-policy-understanding)
8. [Grounding and Verification System](#section-8-grounding-and-verification-system)
9. [Conversational Policy Q&A Chatbot](#section-9-conversational-policy-qa-chatbot)
10. [Multilingual Architecture](#section-10-multilingual-architecture)
11. [AI Image Generation Architecture](#section-11-ai-image-generation-architecture)
12. [End-to-End User Workflows](#section-12-end-to-end-user-workflows)
13. [Backend Architecture](#section-13-backend-architecture)
14. [Frontend Architecture](#section-14-frontend-architecture)
15. [API Documentation](#section-15-api-documentation)
16. [Data Flow and Internal Communication](#section-16-data-flow-and-internal-communication)
17. [Security and Reliability](#section-17-security-and-reliability)
18. [Performance and Optimization](#section-18-performance-and-optimization)
19. [Limitations and Future Improvements](#section-19-limitations-and-future-improvements)
20. [Project Execution Guide](#section-20-project-execution-guide)
21. [Viva and Technical Interview Preparation](#section-21-viva-and-technical-interview-preparation)

---

## Section 1: Project Overview

### Project Summary
**PolicyVision AI** is a document-grounded, multimodal generative AI platform that transforms dense, multi-page insurance policy PDFs (and free-text policy excerpts) into plain-language summaries, citation-backed Q&A responses, and 1024×1024 (150 DPI) visual explainers (coverage infographics and dual-path claims flowcharts).

### Technical Overview
The application consists of a **FastAPI** backend (`backend/app/main.py`) and a **React 18 + TypeScript + Tailwind CSS** frontend (`frontend/src/App.tsx`). When a user uploads a policy document, the backend parses it using **PyMuPDF (`fitz`)** and **`pymupdf4llm`**, cleans and chunks the text by section headings, and indexes it into a **Hybrid RAG** pipeline (`backend/app/services/rag_pipeline.py`) combining dense semantic embeddings (`BAAI/bge-m3` with a pure-Python subword fallback) and sparse **BM25Okapi** keyword scoring fused via **Reciprocal Rank Fusion (RRF)** and heuristic reranking.

Extracted passages drive three core capabilities:
1. **Structured Field Extraction & 3-Section Simplification** (`backend/app/services/llm_engine.py`): Extracts coverage type, limits, premiums, exclusions, and claim procedures, producing a Flesch-Kincaid Grade 1–8 summary (*What is Covered*, *What is Not Covered*, *How to Claim*) with numeric preservation and statement-level RAG verification.
2. **Multimodal Visual Explainer Synthesis** (`backend/app/services/image_generator.py`): Combines a `VisualPlanningEngine` (`@cf/meta/llama-3.3-70b-instruct-fp8-fast`), `DynamicImagePromptGenerator`, AI diffusion artwork via **Cloudflare Workers AI** (**FLUX.2 [dev]** primary with **FLUX.2 [klein] 9B** & **Leonardo Lucid Origin** fallbacks), deterministic **Pillow** layout/typography rendering (`MultilingualRenderer`) with **Noto Sans** Indic fonts, and a **VLM/Perceptual Quality Gate** (`VLMQualityEvaluator` using `@cf/meta/llama-4-scout-17b-16e-instruct`).
3. **Conversational Policy Q&A** (`backend/app/services/qa_engine.py`): Answers user questions strictly from retrieved policy passages, attaches inline source citations, maintains a 10-message FIFO session history, and asynchronously triggers Q&A visual generation for quantifiable or procedural answers.

### Why This Project Is Needed & Target Users
- **Policyholders:** Understand exact sum insured, room rent sub-limits, co-payments, waiting periods, and cashless vs. reimbursement claim steps without misinterpreting legal jargon.
- **Insurance Agents, Advisors & Onboarding Teams:** Generate Customer Information Sheet (CIS)-style visual explainers and multilingual summaries in seconds instead of waiting weeks for manual graphic design.
- **Compliance & Operations Reviewers:** Inspect passage-level citations (document name, page number, section heading, relevance score) for every generated explanation and answer.

### How It Differs from a Normal PDF Summarizer or Chatbot
| Capability | Standard PDF Chatbot / Summarizer | PolicyVision AI |
|---|---|---|
| **Retrieval** | Usually dense-only vector search | **Hybrid RAG**: Insurance query expansion + Dense cosine + Sparse BM25Okapi + RRF (`k=60`) + heuristic reranker |
| **Hallucination Control** | Prompt-only instructions | Retrieval threshold filtering (`min_score`), `verify_statements()` check, and verbatim numeric preservation |
| **Output Format** | Plain text only | **Multimodal**: 3-section plain-language summary + Q&A + 1024×1024 150 DPI PNG infographics & flowcharts |
| **Typography & Numbers in Images** | Diffusion models often garble numbers and Indic scripts | **Hybrid Rendering**: Diffusion generates 3D artwork only; **Pillow** deterministically renders exact numbers and Unicode text |
| **Export** | Copy-paste text | 150 DPI PNGs with embedded PNG metadata + bundled ZIP with ReportLab PDF summary & manifest |

---

## Section 2: Problem Statement and Proposed Solution

### Real-World Problems with Insurance Policies
1. **Complex Legal Terminology:** Policy wordings span 30–100 pages of dense legal and medical terminology (e.g., *proportionate deduction*, *pre-existing disease waiting period*, *TPA pre-authorization*).
2. **Difficult-to-Understand Coverage Clauses:** Critical sub-limits (such as 1% room rent caps or ICU limits) are buried inside tables and multi-column layouts.
3. **Hidden Exclusions and Waiting Periods:** Policyholders frequently discover 30-day initial, 24-month specific-illness, or 36/48-month PED waiting periods only when a claim is rejected.
4. **Confusing Claim Procedures:** Distinguishing between *Cashless* (network hospital, pre-authorization) and *Reimbursement* (non-network, post-discharge dossier submission) workflows is error-prone under medical emergencies.
5. **Language Barriers:** Most policy contracts are issued in English, creating comprehension barriers for regional-language speakers across India.
6. **Information Retrieval in Large Documents:** Finding a specific clause or numeric limit across a large PDF requires manual searching.

### How PolicyVision AI Addresses These Problems
- **Structured Parsing & Preprocessing:** `DocumentProcessor` and `TextPreprocessor` (`backend/app/services/document_processor.py`) strip running headers/footers, de-hyphenate broken words, preserve page numbers and table rows, and extract clause codes (`Section`, `Clause`, `Schedule`, `Condition`, `Article`).
- **Exact Numeric & Term Retrieval:** `BM25Index` + `InsuranceQueryExpander` (`backend/app/services/rag_pipeline.py`) expand colloquial terms (e.g., `ped`, `copay`, `ncb`, `cashless`) into IRDAI terminology and match exact currency amounts (`₹`, `Rs.`) and percentages.
- **Plain-Language 3-Section Breakdown:** `LLMEngine.simplify()` (`backend/app/services/llm_engine.py`) organizes policy details into *What is Covered*, *What is Not Covered*, and *How to Claim*, targeting Flesch-Kincaid Grade 1–8 readability.
- **Visual Infographics & Dual-Path Flowcharts:** `VisualPlanningEngine` and `MultilingualRenderer` convert coverage limits and claim workflows into scannable bento cards and dual-path cashless/reimbursement flowcharts.
- **Multilingual Support:** Supports English (`en`) and 8 Indian languages (`hi`, `ta`, `te`, `kn`, `ml`, `bn`, `mr`, `gu`) with Unicode script purity validation and Noto Sans font rendering.

---

## Section 3: Complete Technology Stack

Only technologies verified in `backend/requirements.txt`, `frontend/package.json`, `Dockerfile`, `docker-compose.yml`, and the application source code are listed below.

### 1. Frontend
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **React 18** (`react`, `react-dom` `^18.3.1`) | `frontend/src/` | Component-based SPA UI for landing, auth, upload, viewer, Q&A, and export | Declarative state/UI management and ecosystem maturity |
| **TypeScript** (`^5.4.5`) | `frontend/src/**/*.ts(x)` | Static typing for API responses, citations, and component props | Prevents runtime contract mismatches with FastAPI schemas |
| **Tailwind CSS** (`^3.4.3`), `postcss`, `autoprefixer` | `frontend/src/index.css`, components | Utility-first responsive styling | Rapid, consistent UI development without custom CSS boilerplate |
| **Vite** (`^5.2.11`, `@vitejs/plugin-react`) | `frontend/vite.config.ts` | Dev server (port 3000), `/api` proxy to `:8000`, production bundler | Fast HMR and lightweight production static builds |
| **Lucide React** (`^0.378.0`) | `frontend/src/components/`, `pages/` | Crisp SVG UI icons | Avoids maintaining custom SVG icon sets |
| **clsx** (`^2.1.1`), **tailwind-merge** (`^2.3.0`) | `frontend/package.json` | Conditional and conflict-free Tailwind class merging | Clean dynamic class composition |

### 2. Backend
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **Python 3.11+** | `backend/`, `Dockerfile` | Core backend runtime | Dominant ecosystem for NLP, PDF parsing, and Pillow/AI integration |
| **FastAPI** (`>=0.110.0`) | `backend/app/main.py`, `routers/` | REST API framework, OpenAPI docs (`/docs`), CORS & session middleware | Automatic request validation, OpenAPI generation, and clean router modularization |
| **Uvicorn** (`uvicorn[standard]>=0.28.0`) | `Dockerfile`, `start_app.bat` | ASGI web server | High-performance async/threaded request serving |
| **python-multipart** (`>=0.0.9`) | `backend/app/routers/documents.py` | Multipart form-data parsing for PDF uploads (`UploadFile`) | Required by FastAPI for file upload handling |
| **concurrent.futures** (Python stdlib) | `document_processor.py`, `rag_pipeline.py`, `llm_engine.py`, `generate.py`, `qa_engine.py`, `image_generator.py`, `export_service.py` | Per-stage hard timeouts and background task execution (`ThreadPoolExecutor`) | Prevents hanging requests on slow PDF parsing, LLM calls, or image generation |

### 3. Document Processing
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **PyMuPDF (`fitz`)** (`pymupdf>=1.24.0`) | `backend/app/services/document_processor.py` | PDF opening, password-protection check, page count check, text/pixmap extraction | Fast C-backed PDF parsing without manual PDF binary decoding |
| **pymupdf4llm** (`>=0.0.17`) | `backend/app/services/document_processor.py` | Page-by-page Markdown extraction preserving headings, lists, and tables | Preserves document structure far better than raw plain-text dumps |
| **pytesseract** *(optional runtime import)* | `backend/app/services/document_processor.py` (when `ENABLE_OCR=True`) | OCR fallback for scanned PDFs with `<20` chars extracted | Handles image-only PDFs without building an OCR engine |

### 4. LLM and Inference
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **Groq API** (`https://api.groq.com/openai/v1/chat/completions` via `httpx`) | `llm_engine.py`, `visual_planning_engine.py` | Cloud inference for `qwen/qwen3.8-27b` (and fallbacks `openai/gpt-oss-120b`, `openai/gpt-oss-20b`) | Ultra-fast LPU inference via standard OpenAI-compatible REST API |
| **Cloudflare Workers AI** (`@cf/meta/llama-3.3-70b-instruct-fp8-fast` via `httpx`) | `visual_planning_engine.py` | Primary LLM option for structured `VisualPlan` JSON generation (`CF_PLANNER_MODEL`) | Free-tier serverless inference when `CF_ACCOUNT_ID` & `CF_API_TOKEN` are set |
| **llama-cpp-python** *(optional)* | `llm_engine.py` (`backend="llama_cpp"`) | Local GGUF inference (`models/llama-3.1-8b-instruct.Q4_K_M.gguf`) | Offline CPU/GPU inference without cloud API dependency |
| **transformers** *(optional / transitive)* | `llm_engine.py` (`backend="transformers"`) | Local Hugging Face `text-generation` pipeline | Alternative local model loading |
| **textstat** (`>=0.7.3`) | `llm_engine.py` (`compute_fk_grade`) | Flesch-Kincaid Grade Level calculation | Standardized readability scoring with custom regex fallback |

### 5. Embedding Models
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **Sentence-Transformers** (`>=2.6.1`) with **`BAAI/bge-m3`** | `backend/app/services/rag_pipeline.py` | Multilingual dense semantic embeddings (`normalize_embeddings=True`) | Pre-trained 100+ language semantic representations (up to 8192 tokens) |
| **SimpleSemanticEmbedder** (Custom pure-Python) | `backend/app/services/rag_pipeline.py` | 128-dim hashed token + character 3-gram fallback embedder | Guarantees zero-crash <2ms operation when PyTorch/`bge-m3` is unavailable |

### 6. Vector Database
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **ChromaDB** (`chromadb>=0.4.24`) | `backend/app/services/rag_pipeline.py` (`backend/chroma_data`) | Persistent per-session vector collection storage (`PersistentClient`) | Built-in metadata and embedding persistence on disk |
| **In-Memory Session Store** (`_store`) | `backend/app/services/rag_pipeline.py` | Primary fast retrieval store per `session_id` | Sub-millisecond cosine similarity lookup per session |

### 7. RAG and Retrieval
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **BM25Index** (Custom Pure-Python) | `backend/app/services/rag_pipeline.py` | BM25Okapi (`k1=1.5`, `b=0.75`) sparse inverted index with RSJ-IDF | Zero external C++ dependencies; preserves `₹`, `%`, and policy codes |
| **InsuranceQueryExpander** | `backend/app/services/rag_pipeline.py` | Expands 17 insurance abbreviations/terms to IRDAI synonyms | Bridges colloquial user queries with formal policy wording |
| **RRF + FastCrossReranker** | `backend/app/services/rag_pipeline.py` | Reciprocal Rank Fusion (`k=60`) + heuristic joint alignment reranking | Balances semantic intent with exact numerical/keyword matches |

### 8. Image Generation
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **Cloudflare Workers AI FLUX.2 [dev]** (`@cf/black-forest-labs/flux-2-dev`) | `image_generator.py` (`_call_cloudflare_image_model`) | Primary 3D editorial artwork generation via `multipart/form-data` REST API | Frontier photorealism, studio lighting, and prompt adherence without local GPU |
| **Cloudflare Workers AI Fallbacks** (`@cf/black-forest-labs/flux-2-klein-9b`, `@cf/leonardo/lucid-origin`) | `image_generator.py` (`_try_cloudflare_models`) | Automatic fallback diffusion cascade if primary model fails or times out | High-availability 1024×1024 artwork synthesis |
| **Cloudflare VLM** (`@cf/meta/llama-4-scout-17b-16e-instruct`) | `vlm_quality_evaluator.py` | Multimodal visual quality evaluation (`CF_VISION_MODEL`) of generated 1024×1024 explainers | Automated visual critique and scoring against `VisualPlan` |

### 9. Image Processing, Typography, and Export
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **Pillow (`PIL`)** (`>=10.2.0`) | `multilingual_renderer.py`, `image_generator.py`, `vlm_quality_evaluator.py`, `export_service.py` | 1024×1024 canvas drawing, rounded bento cards, artwork compositing, 150 DPI PNG + metadata embedding, perceptual edge/variance checks | Deterministic pixel-accurate rendering without garbling numbers |
| **Google Noto Sans Fonts** (`backend/fonts/NotoSans-*.ttf`) | `backend/fonts/`, `language_utils.py`, `multilingual_renderer.py` | TrueType Unicode glyph rendering for 8 Indian scripts | Prevents "tofu" boxes (`□□□`) on Indic scripts |
| **ReportLab** (`>=4.1.0`) | `export_service.py` | Generates `Policy_Summary_Explanation.pdf` inside session ZIP export | Reliable programmatic PDF generation with raw-PDF fallback |
| **zipfile** (Python stdlib) | `export_service.py` | Bundles PNG visuals, PDF summary, and `manifest.txt` into `.zip` | Standard lossless archive packaging |

### 10. Multilingual Support
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **`language_utils.py`** | `backend/app/utils/language_utils.py` | Unicode script range definitions (`SCRIPT_RANGES`) and `check_script_purity()` | Ensures ≥95% target-script purity while ignoring numbers/IDs |
| **`LABEL_TRANSLATIONS`** | `multilingual_prompt_builder.py` | Pre-verified UI label dictionaries for `en`, `hi`, `ta`, `te`, `kn`, `ml`, `bn`, `mr`, `gu` | Deterministic zero-latency translation of standard headings |

### 11. API Communication & Validation
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **httpx** (`>=0.27.0`) | `llm_engine.py`, `image_generator.py`, `visual_planning_engine.py`, `vlm_quality_evaluator.py` | Synchronous HTTP client for Groq and Cloudflare Workers AI | Clean timeout handling and JSON/multipart/binary support |
| **Pydantic v2 & pydantic-settings** (`>=2.6.0`, `>=2.2.0`) | `config.py`, `routers/*.py` | Environment variable loading (`.env`) and request body validation | Enforces strict input constraints and type safety |
| **Fetch API** | `frontend/src/api/client.ts` | Frontend-to-backend `/api/v1/*` HTTP requests with `credentials: 'include'` | Native browser HTTP client with cookie & Bearer token support |

### 12. Testing & Infrastructure
| Technology | Where Used | Responsibility | Why Selected Over Manual Implementation |
|---|---|---|---|
| **Pytest** (`>=8.1.0`) & **pytest-asyncio** (`>=0.23.0`) | `backend/tests/` (12 test files) | Unit, API, and integration testing | Automated regression verification |
| **Hypothesis** (`>=6.100.0`) | `backend/tests/` | Property-based testing for formal invariants (bounds, numeric preservation, FIFO, resolution) | Discovers edge cases across randomized inputs |
| **Docker & Docker Compose** | `Dockerfile`, `docker-compose.yml` | Multi-stage frontend build + Python 3.11-slim backend (port 7860 / 8000) | Reproducible containerized deployment (including Hugging Face Spaces) |

> **Note on Unused Declared Dependencies:** `requirements.txt` also lists `redis>=5.0.3`, `langchain>=0.1.14`, `langchain-community>=0.0.31`, and `jinja2>=3.1.3`. Inspection of `backend/app/` confirms that `SessionManager` uses in-memory storage only (Redis is not yet wired), and `langchain`/`jinja2` are not imported in `backend/app/`.

---

## Section 4: Complete System Architecture

### High-Level Architecture Diagram

```mermaid
flowchart TB
    User([User / Policyholder]) --> FE["React 18 + Tailwind UI<br/>(UploadPage, ViewerPage, QAPage, ExportPage)"]
    FE -->|"/api/v1/* (Cookie session_id + Bearer)"| API["FastAPI Backend + Session Middleware<br/>(backend/app/main.py)"]

    subgraph Routers ["API Routers (backend/app/routers/)"]
        R_DOC["documents.py<br/>/upload, /text, /status"]
        R_GEN["generate.py<br/>/explanation, /coverage-visual, /claims-visual"]
        R_QA["qa.py<br/>/ask, /history"]
        R_EXP["export.py<br/>/image/{id}, /session-zip"]
    end

    API --> Routers

    R_DOC --> DP["DocumentProcessor & TextPreprocessor<br/>(PyMuPDF / pymupdf4llm)"]
    DP --> CHUNK["Hierarchical Parent-Child Chunking<br/>(512-word chunks, 64-word overlap)"]
    CHUNK --> EMB["Embedding Generator<br/>(BAAI/bge-m3 or SimpleSemanticEmbedder)"]
    CHUNK --> BM25["BM25Okapi Sparse Index<br/>(BM25Index)"]
    EMB --> VDB[("Session Memory Store<br/>+ ChromaDB PersistentClient")]

    R_GEN --> RAG["Hybrid Retrieval Pipeline<br/>(Query Expander + Dense + BM25 + RRF k=60 + Reranker)"]
    R_QA --> RAG
    VDB --> RAG
    BM25 --> RAG

    RAG --> LLM["LLMEngine<br/>(Groq Qwen3.8-27B / Fallback / Heuristics)"]
    LLM --> VER["Grounding & Verification<br/>(verify_statements + Numeric Preservation)"]

    VER --> R_GEN
    RAG --> QAE["QAEngine<br/>(10-slot FIFO History + Citations)"]
    QAE --> LLM

    R_GEN --> VP["VisualPlanningEngine<br/>(Cloudflare Llama-3.3-70B / Groq / Grounded Heuristic)"]
    VP --> IPG["DynamicImagePromptGenerator"]
    IPG --> IG["ImageGenerator (ThreadPoolExecutor)"]
    QAE -->|"is_visual_needed=True"| IG

    IG --> DIFF["Cloudflare Diffusion Cascade<br/>FLUX.2 [dev] → FLUX.2 [klein] 9B → Lucid Origin"]
    DIFF --> MR["MultilingualRenderer (Pillow 1024x1024, 150 DPI)<br/>+ Noto Sans Indic Fonts + Shadow Cards"]
    MR --> VLM["VLMQualityEvaluator<br/>(CF Llama-4-Scout or Perceptual Metrics)"]
    VLM -->|"Pass / Max 2 Attempts"| CACHE[("File Cache<br/>file_cache/sessions/{sid}/{id}.png")]
    CACHE --> R_EXP
    R_EXP --> FE
```

### Component Breakdown & Communication
1. **Frontend (`frontend/src/`)**: A single-page React application communicating with the backend via `APIClient` (`frontend/src/api/client.ts`). In development, Vite proxies `/api` to `http://127.0.0.1:8000`. In Docker production, the built `frontend_dist` is copied into the container.
2. **FastAPI Middleware (`backend/app/main.py`)**: Every HTTP request passes through `session_middleware`, which reads `session_id` from cookies or the `X-Session-ID` header (or generates a UUID), attaches it to `request.state.session_id`, and sets an `httponly`, `samesite="lax"` cookie.
3. **Document & RAG Layer (`document_processor.py`, `rag_pipeline.py`)**: Processes uploaded PDFs or text synchronously (with a 60s thread timeout) and indexes chunks into both the in-memory `RAGPipeline._store[session_id]` and `BM25Index`, plus optional ChromaDB persistence (`backend/chroma_data`).
4. **LLM & Verification Layer (`llm_engine.py`, `rag_pipeline.py`)**: `LLMEngine` calls Groq's REST API via `httpx` (or local/heuristic fallbacks). `rag_pipeline.verify_statements()` validates generated summary sections against the indexed document.
5. **Visual Generation & Storage (`generate.py`, `image_generator.py`, `export_service.py`)**: Visual generation runs asynchronously in a `ThreadPoolExecutor(max_workers=4)` and stores task state in `session["active_tasks"][task_id]`. The frontend polls `GET /api/v1/generate/status/{task_id}` until `status === "complete"`, then fetches the PNG from `GET /api/v1/export/image/{image_id}`.

---

## Section 5: PDF Upload and Document Processing Pipeline

The upload and parsing pipeline is implemented in `backend/app/routers/documents.py` and `backend/app/services/document_processor.py`.

### Execution Flow
1. **Upload API (`POST /api/v1/documents/upload`)**:
   - Accepts `UploadFile` (`multipart/form-data`).
   - Checks filename ends with `.pdf` (case-insensitive); otherwise returns `UNSUPPORTED_FORMAT`.
   - Reads `file_bytes = await file.read()`.
   - Immediately updates `session_manager` with `index_status: "indexing"` and clears previous `visual_explainers`, `simplified_explanation`, `active_tasks`, and `extracted_fields`.
2. **File Validation (`DocumentProcessor.process_pdf`)**:
   - Validates `.pdf` extension (`UNSUPPORTED_FORMAT`).
   - Validates `len(file_bytes) <= 50 MB` (`settings.MAX_FILE_SIZE_BYTES`); otherwise raises `FILE_TOO_LARGE`.
   - Submits `_parse_pdf_worker` to a `ThreadPoolExecutor(max_workers=1)` with a **60-second timeout** (`PROCESSING_TIMEOUT`).
3. **PDF Parsing (`_parse_pdf_worker`)**:
   - Opens stream with `fitz.open(stream=file_bytes, filetype="pdf")` (PyMuPDF). Raises `CORRUPTED_PDF` on failure.
   - Checks `doc.needs_pass`; raises `PASSWORD_PROTECTED` if encrypted.
   - Checks `len(doc) <= 100` pages (`settings.MAX_PDF_PAGES`); raises `PAGE_LIMIT_EXCEEDED` if exceeded.
   - *(Fallback)*: If `fitz` is not installed, `_fallback_pdf_parser` checks the `%PDF` magic header.
4. **Text, Table, and Markdown Extraction (Pass 1)**:
   - Iterates over each page (`0..page_count-1`).
   - Uses `pymupdf4llm.to_markdown(doc, pages=[page_idx])` to preserve headings, lists, and Markdown tables (`| col |`), falling back to `page.get_text("text")` if `pymupdf4llm` fails or is absent.
   - **Optional OCR**: If `settings.ENABLE_OCR` is `True` (default `False`) and `<20` characters are extracted, renders the page at 150 DPI (`page.get_pixmap(dpi=150)`) and runs `pytesseract.image_to_string()`.
5. **Document Preprocessing (`TextPreprocessor`)**:
   - `detect_running_headers_footers()`: Across documents with `>=3` pages, checks the first 2 and last 2 lines of every page; lines (5–80 chars, excluding `Page X of Y`) appearing on `>=25%` of pages (min 2) are flagged as `running_noise`.
   - `clean_text_for_rag()`: Normalizes curly quotes, em-dashes, non-breaking spaces, and bullets (`normalize_unicode`); rejoins hyphenated line-break words (`dehyphenate`); strips `<br>`/HTML tags, Markdown table pipes `|`, `**`, `##`, `<!-- Page N -->`, and `running_noise`.
6. **Structured Chunk Creation & Page-Number Preservation (Pass 2)**:
   - Iterates line-by-line per page (`page_num = page_idx + 1`), tracking `current_heading` (initially `f"Page {page_num}"`) and extracting clause codes via `TextPreprocessor.extract_clause_code()` (regex matching `Section`, `Clause`, `Schedule`, `Condition`, `Article`).
   - Emits typed `DocumentChunk` objects (`heading`, `list_item`, `table_row`, `paragraph`), each preserving `page_number`, `section_heading`, `block_type`, and word-based `token_count`.
   - Note: Because `clean_text_for_rag()` replaces `|` with spaces on line 67 before Pass 2 checks `elif "|" in stripped:` on line 283, `table_row` detection in Pass 2 only triggers if pipes survived or if chunks are constructed directly; `raw_markdown` retains `<!-- Page N -->` markers.
7. **RAG Indexing**:
   - `documents.py` calls `rag_pipeline.index_document(processed_doc, session_id)` (30s timeout) and updates `index_status` to `"ready"` (or `"failed"` on `IndexingError`).

### Sequence Diagram: PDF Upload & Processing

```mermaid
sequenceDiagram
    actor User
    participant FE as UploadPage.tsx
    participant API as POST /api/v1/documents/upload
    participant SM as SessionManager
    participant DP as DocumentProcessor (PyMuPDF)
    participant TP as TextPreprocessor
    participant RAG as RAGPipeline

    User->>FE: Select PDF & click "Orchestrate"
    FE->>API: multipart/form-data (file)
    API->>SM: update_session(index_status="indexing")
    API->>DP: process_pdf(file_bytes, filename)
    DP->>DP: Validate .pdf, <=50MB, <=100 pages, not encrypted
    loop Each Page (1..N)
        DP->>DP: pymupdf4llm.to_markdown() / fitz get_text()
    end
    DP->>TP: detect_running_headers_footers(raw_pages)
    loop Each Page (1..N)
        DP->>TP: clean_text_for_rag() & extract_clause_code()
        DP->>DP: Build DocumentChunk list (with page_number & section_heading)
    end
    DP-->>API: ProcessedDocument
    API->>RAG: index_document(processed_doc, session_id)
    RAG->>RAG: _chunk_document() -> Embeddings -> BM25Index -> Memory/ChromaDB
    RAG-->>API: IndexResult(status="ready")
    API->>SM: update_session(index_status="ready", page_count)
    API-->>FE: APIResponse(success=True, index_status="ready")
```

---

## Section 6: Hybrid RAG Architecture

The Hybrid RAG system is implemented in `backend/app/services/rag_pipeline.py` (`RAGPipeline`).

### A. Document Chunking
`RAGPipeline._chunk_document(doc: ProcessedDocument)` implements a **Hierarchical Parent-Child Chunking Strategy**:
- **Section Grouping:** Groups incoming `DocumentChunk` items by `section_heading` and constructs `parent_text = "\n".join(group)` so every child chunk retains its parent section context.
- **Chunk Size & Overlap:** Configured via `RAGPipeline.__init__(chunk_size=512, chunk_overlap=64)` (measured in whitespace-split words).
- **Heading-Aware Boundaries:** Chunks never span across distinct `section_heading` groups.
- **Atomic Table Rows:** `table_row` blocks are emitted as atomic chunks with the first row's `table_header` prepended if missing.
- **Metadata Attached:** `chunk_id`, `text`, `parent_text`, `document_name`, `page_number`, `section_heading`, `chunk_index`, `block_type`, and `embedding`.
- **Why Necessary:** Insurance policies mix long prose clauses with dense benefit tables; respecting section boundaries prevents mixing unrelated exclusions with coverage benefits, while overlap (`64` words) preserves context across paragraph splits.

### B. Embedding Generation
- **Primary Model:** `BAAI/bge-m3` (`settings.EMBEDDING_MODEL`), loaded via `sentence_transformers.SentenceTransformer` with `normalize_embeddings=True`.
  - **Why Selected:** `BAAI/bge-m3` natively supports 100+ languages (including English and the 8 supported Indian languages) and long input sequences (up to 8192 tokens).
- **Fallback Model:** `SimpleSemanticEmbedder(dim=128)` — a pure-Python deterministic embedder that hashes alphanumeric/currency tokens (`+1.0`) and character 3-grams (`+0.5`) into a 128-dimensional L2-normalized vector. This ensures `<2ms` latency and zero crashes on CPU-only environments where PyTorch/`bge-m3` is not loaded.
- **Storage:** Computed in batches (`_compute_embeddings(texts)`) and stored in `self._store[session_id]` and upserted into ChromaDB (`chromadb.PersistentClient` at `backend/chroma_data`, collection `sess_{session_id}`).

### C. Dense Retrieval
- In `RAGPipeline.retrieve()`, the expanded user query is embedded via `self._compute_embeddings([expanded_query])[0]`.
- Cosine similarity is computed against every stored chunk's `embedding` in `self._store[session_id]` via `_cosine_similarity()` (dot product of normalized vectors, clamped to `[0.0, 1.0]`).
- *(Note: ChromaDB is used for persistence on `upsert`, while runtime retrieval operates on the in-memory `self._store[session_id]` list for low latency.)*

### D. Sparse Retrieval
- Implemented in `BM25Index` using the **BM25Okapi** formula (`k1=1.5`, `b=0.75`) and **Robertson-Spärck Jones IDF**:
  $$\text{IDF}(q) = \ln\left(1 + \frac{N - \text{df}(q) + 0.5}{\text{df}(q) + 0.5}\right)$$
- **Custom Tokenizer:** `re.findall(r"[\w₹%./-]+", text.lower())` — deliberately preserves Indian Rupee symbols (`₹`), percentages (`%`), decimal numbers, and hyphenated clause codes (`36-months`, `2.1`).
- **Why Useful:** Dense embeddings often blur exact numeric thresholds (e.g., `₹5,00,000` vs `₹15,00,000`, `24 hours` vs `48 hours`, `36 months`), whereas BM25Okapi scores exact token matches highly.

### E. Query Expansion & Hybrid Search (RRF)
1. **Insurance Query Expansion (`InsuranceQueryExpander.expand_query`)**: Matches 17 domain terms (`ped`, `pre-existing`, `cashless`, `tpa`, `room rent`, `icu`, `copay`, `co-pay`, `day care`, `daycare`, `ayush`, `no claim bonus`, `ncb`, `restore`, `recharge`, `waiting period`, `exclusions`, `claim`) and appends up to 2 canonical IRDAI synonyms to the query.
2. **Reciprocal Rank Fusion (RRF)**: Ranks all chunks independently by `dense_scores` and `bm25_scores`, then fuses them with `k_rrf = 60`:
   $$\text{RRF}(d) = \frac{0.55}{60 + \text{rank}_{\text{dense}}(d)} + \frac{0.45}{60 + \text{rank}_{\text{bm25}}(d)}$$
3. **Candidate Pool & Reranking**: Takes the top 25 RRF candidates and scores each with `FastCrossReranker.rerank_candidate()` (a heuristic composite scorer, not a neural cross-encoder):
   $$\text{Score} = 0.45 \cdot \text{cosine} + 0.30 \cdot \frac{\text{bm25}}{\max(\text{bm25})} + 0.15 \cdot \text{term\_coverage} + \text{phrase\_bonus}_{0.25} + \text{heading\_bonus}_{0.10}$$

### F. Retrieval and Context Construction
- Passages with `relevance >= threshold` (`min_score`, default `0.35`; `0.1` for broad summary/visual generation) are sorted descending and sliced to `top_k` (typically `5` or `8`).
- Each `RetrievedPassage` carries `chunk_id`, `text`, `document_name`, `page_number`, `section_heading`, and `relevance_score`, preserving full citation metadata for the LLM and frontend.
- Results are cached per session in `self._query_cache[session_id]`.

### G. Dense vs. Sparse vs. Hybrid Comparison
| Aspect | Dense Retrieval Only | Sparse (BM25) Only | PolicyVision Hybrid RAG |
|---|---|---|---|
| **Semantic Synonyms** | Strong ("hospital bill" ↔ "inpatient") | Weak (misses synonyms) | Strong (Dense + `InsuranceQueryExpander`) |
| **Exact Numbers & Codes** | Weak (`₹5L` vs `₹15L` look similar) | Strong (exact token match) | Strong (`BM25Index` + `0.45` RRF weight) |
| **Ranking Stability** | Sensitive to scale | Sensitive to term frequency | Calibrated via RRF (`k=60`) + `FastCrossReranker` |

```mermaid
flowchart LR
    Q["User Query"] --> QE["InsuranceQueryExpander<br/>(IRDAI Synonyms)"]
    QE --> D_EMB["Dense Embedder<br/>(bge-m3 / Subword Fallback)"]
    QE --> S_TOK["BM25 Tokenizer<br/>([\\w₹%./-]+)"]
    D_EMB --> D_SIM["Cosine Similarity<br/>(All Session Chunks)"]
    S_TOK --> S_BM25["BM25Okapi Score<br/>(k1=1.5, b=0.75)"]
    D_SIM --> RRF["Reciprocal Rank Fusion<br/>0.55/(60+r_d) + 0.45/(60+r_s)"]
    S_BM25 --> RRF
    RRF --> TOP25["Top 25 Candidates"]
    TOP25 --> RERANK["FastCrossReranker<br/>(Cosine + BM25 + Overlap + Phrase + Heading)"]
    RERANK --> FILT["Filter >= min_score & Top-K"]
    FILT --> OUT["RetrievedPassage[] + Citations"]
```

---

## Section 7: LLM Processing and Policy Understanding

Implemented in `backend/app/services/llm_engine.py` (`LLMEngine`) and `backend/app/services/visual_planning_engine.py`.

### Integrated LLMs & Inference Providers
1. **Primary Cloud Provider — Groq API** (`https://api.groq.com/openai/v1/chat/completions` via `httpx.post`, 20s timeout):
   - Primary model: `settings.GROQ_MODEL` (default `"qwen/qwen3.8-27b"`).
   - Automatic fallback chain in `_call_groq()`: `[settings.GROQ_MODEL, "qwen/qwen3.8-27b", "openai/gpt-oss-120b", "openai/gpt-oss-20b"]`.
2. **Secondary Cloud Provider — Cloudflare Workers AI** (`VisualPlanningEngine._call_llm()`):
   - Uses `settings.CF_PLANNER_MODEL` (`@cf/meta/llama-3.3-70b-instruct-fp8-fast`) when `CF_ACCOUNT_ID` and `CF_API_TOKEN` are configured, falling back to Groq.
3. **Local Offline Backends** (`LLMEngine._init_model()`):
   - `llama_cpp`: Loads GGUF model from `settings.LLM_MODEL_PATH` (`models/llama-3.1-8b-instruct.Q4_K_M.gguf`, `n_ctx=2048`).
   - `transformers`: Loads Hugging Face `pipeline("text-generation")`.
4. **Deterministic Heuristic Fallback**: If no cloud key or local model is active, `LLMEngine` uses keyword/regex extraction so the pipeline never crashes.

### Core LLM Tasks
- **Structured JSON Field Extraction (`extract_fields`, 120s timeout):**
  - Sends the top 4 passages to Groq (with `response_format={"type": "json_object"}`) or local LLM to extract 5 `PolicyField` keys: `coverage_type`, `coverage_limits`, `premium_details`, `exclusions`, `claim_procedures`. Missing fields are set to `null` (`status="not_found"`). Falls back to regex/keyword scanning over passages if Groq fails.
- **Policy Clause Simplification (`simplify`, 15s timeout + 1 automatic retry):**
  - Constructs a 3-section `SimplifiedExplanation`: `what_is_covered`, `what_is_not_covered`, and `how_to_claim`.
  - *(Implementation Detail)*: `_simplify_worker()` synthesizes these 3 sections deterministically from `PolicyFields` and extracted numbers, appends any missing numeric tokens, and enforces Flesch-Kincaid Grade Level `<= 8` via `compute_fk_grade()` (with lexical simplification and clamping if needed).
- **Claim Step Extraction (`extract_claim_steps`):**
  - Parses numbered steps and claim keywords (`intimate`, `submit document`, `discharge`, `settlement`, `claim form`) into `ClaimStep` objects, tagging `cashless` vs. `reimbursement` paths (capped at 20 steps; >20 returns `[]`).
- **Visual Spec & Plan Extraction:**
  - `VisualPlanningEngine._generate_plan_via_llm()` prompts the LLM for a structured `VisualPlan` JSON (`title`, `subtitle`, `art_direction`, `composition_style`, `color_palette`, `hero_artwork_prompt`, `hero_metric`, `sections`, `process_steps`, `decision_question`, `compliance_footer`).
  - `LLMEngine.extract_visual_spec()` also exists to extract multilingual JSON specs via Groq.
- **Multilingual Responses (`translate`, 20s timeout):**
  - If a local `self._model` (`llama_cpp`/`transformers`) is loaded, prompts it for JSON translation with strict numeric preservation.
  - Otherwise (including when using Groq or heuristic mode), uses dictionary-mapped templates for the 8 Indian languages (`hi`, `ta`, `te`, `kn`, `ml`, `bn`, `mr`, `gu`) while appending extracted numeric values.

### Why an LLM Is Necessary
Insurance policies vary widely in layout, phrasing, and product domain (health, motor, life, travel). An LLM is needed to map unstructured legal prose into structured `PolicyFields` JSON, synthesize natural conversational answers in Q&A, and plan domain-appropriate `VisualPlan` layouts.

---

## Section 8: Grounding and Verification System

PolicyVision AI uses both **programmatic verification** and **prompt-based constraints** to minimize hallucinations:

### Programmatic Verification Logic (Code-Enforced)
1. **Retrieval Thresholding (`RAGPipeline.retrieve` & `QAEngine.ask`)**:
   - In `QAEngine.ask()`, retrieval uses `min_score=0.35`. If no passages meet `0.35`, `QAEngine` **short-circuits** before calling the LLM and returns: *"This information is not available in the provided document. Try rephrasing or uploading a more complete document."*
2. **Statement-Level Verification (`RAGPipeline.verify_statements`)**:
   - Called in `POST /api/v1/generate/explanation` on `[what_is_covered, what_is_not_covered, how_to_claim]`.
   - Retrieves `top_k=1` per statement with `min_score=0.35` and returns `VerificationResult(statement, supported=True/False, source_chunk_id, relevance_score)` in the API response. *(Note: Unlike `QAEngine`, `/generate/explanation` reports the `verifications` array to the client rather than withholding sections that fail the threshold.)*
3. **Numeric & Financial Value Preservation (`LLMEngine._extract_numbers` & `_simplify_worker`)**:
   - Extracts currency amounts (`₹`, `Rs.`), percentages (`%`), and time periods (`days`, `months`, `years`, `hours`, `weeks`) from source passages and fields.
   - Verifies that every extracted numeric token appears in the simplified explanation; any missing token is explicitly appended to `what_is_covered`.
4. **Citation Generation (`SourceCitation`)**:
   - Every `SimplifiedExplanation`, `QAAnswer`, and `VisualPlan` attaches `SourceCitation` objects containing `document_name`, `page_number`, `section_heading`, `passage_text[:200]`, and `relevance_score`.
5. **Deterministic Canvas Typography (`MultilingualRenderer`)**:
   - Financial numbers and clause headings are rendered onto the final PNG by Pillow from `VisualPlan` data—never by the diffusion model—preventing diffusion number hallucinations.

### Prompt-Based Constraints (LLM-Instructed)
- Field extraction prompts instruct: *"You MUST only use information from the provided passages... If a field is missing, set its value to null."*
- Q&A system prompt instructs: *"Answer the user's question clearly, professionally, and concisely using only the provided policy passages."*
- Visual planning prompt instructs: *"NEVER invent or fabricate policy benefits."*

---

## Section 9: Conversational Policy Q&A Chatbot

Implemented in `backend/app/routers/qa.py`, `backend/app/services/qa_engine.py`, `backend/app/services/session_manager.py`, and `frontend/src/pages/QAPage.tsx`.

### Step-by-Step Execution Flow
1. **User Submits Question:** In `QAPage.tsx`, the user types a question or clicks a chip in `PromptSuggestionChips`. The frontend optimistically appends the user message and calls `POST /api/v1/qa/ask` with `{ question, style, language }`.
2. **Session & Document Check:** `qa.py` verifies `session_manager.get_session(session_id)` has an active `policy_document` (returning `NO_DOCUMENT` if missing).
3. **Hybrid RAG Retrieval:** `QAEngine.ask()` calls `self.rag.retrieve(query=question, session_id=session_id, top_k=5, min_score=0.35)`.
4. **Out-of-Context Handling:** If `passages` is empty, `QAEngine` records both messages in `qa_history` and returns `no_content_message: True` with the standard unavailable-information message.
5. **Conversation History Maintenance:** `SessionManager.add_qa_message()` stores up to `MAX_QA_HISTORY = 10` messages in `session["qa_history"]` using **FIFO eviction** (`while len(history) > 10: history.pop(0)`). Additionally, `SessionManager.get_session()` clears `qa_history` after **30 minutes of Q&A inactivity** (`QA_INACTIVITY_MINUTES = 30`).
   - *(Implementation Note)*: `QAEngine.ask()` passes `history_msgs = raw_history[-10:]` to `LLMEngine.answer_question()`, **however**, `answer_question()` currently only sends the retrieved `passages` and current `question` to `_call_groq()` without formatting `conversation_history` into the Groq `messages` array.
6. **Answer & Citation Generation:** `LLMEngine.answer_question()` (10s timeout) calls Groq with the top 4 passages (or falls back to formatted top passage text) and builds `SourceCitation` objects for all retrieved passages.
7. **Automatic Visual Triggering:** `answer_question()` sets `is_visual_needed = True` if the question contains quantitative/procedural keywords (`"how much"`, `"limit"`, `"amount"`, `"cost"`, `"sum"`, `"steps"`, `"how to claim"`, `"process"`, `"compare"`, `"difference"`, `"percentage"`, `"%"`, `"₹"`, `"rs"`) or the top passage mentions steps/limits. When `True`, `QAEngine` builds a prompt via `VisualPromptBuilder.build_qa_visual_prompt()` and submits `image_generator.generate()` to `ThreadPoolExecutor(max_workers=4)`, returning `visual_task_id`.
8. **Multilingual Q&A Note:** While `QuestionRequest` accepts `language` and passes it to `build_qa_visual_prompt()`, `LLMEngine.answer_question()` does not currently instruct Groq to reply in `language`.
9. **Shared Knowledge Base:** `QAEngine` uses `shared_rag_pipeline` (the same singleton `rag_pipeline` instance populated during `/documents/upload` or `/documents/text`).

```mermaid
sequenceDiagram
    actor User
    participant FE as QAPage.tsx
    participant API as POST /api/v1/qa/ask
    participant QAE as QAEngine
    participant RAG as RAGPipeline (Shared)
    participant LLM as LLMEngine (Groq)
    participant SM as SessionManager
    participant IG as ImageGenerator

    User->>FE: Submit policy question
    FE->>API: {question, style, language}
    API->>QAE: ask(question, session_id, style, language)
    QAE->>RAG: retrieve(question, session_id, top_k=5, min_score=0.35)
    alt No passages >= 0.35
        QAE->>SM: add_qa_message (user + no-content assistant)
        QAE-->>API: {answer: "not available", citations: [], no_content_message: true}
    else Passages found
        QAE->>LLM: answer_question(question, passages, history_msgs) [10s timeout]
        LLM-->>QAE: QAAnswer(text, is_visual_needed, citations)
        QAE->>SM: add_qa_message (FIFO max 10, 30m TTL)
        opt is_visual_needed == True
            QAE->>IG: executor.submit(generate, visual_type="qa_answer")
        end
        QAE-->>API: {answer, citations, visual_task_id}
    end
    API-->>FE: Render answer + Citation chips
```

---

## Section 10: Multilingual Architecture

### Supported Languages
PolicyVision AI supports **9 languages** (English + 8 Indian languages), defined in `backend/app/utils/language_utils.py` (`LANGUAGE_NAMES` and `SCRIPT_RANGES`) and `frontend/src/pages/UploadPage.tsx`:

| Code | Language | Script | Unicode Block (`SCRIPT_RANGES`) | Font File in `backend/fonts/` |
|---|---|---|---|---|
| `en` | English | Latin | ASCII (`< 256`) | System fallback (`arial.ttf` / `segoeui.ttf`) |
| `hi` | Hindi (हिन्दी) | Devanagari | `0x0900–0x097F` | `NotoSans-hi.ttf` |
| `mr` | Marathi (मराठी) | Devanagari | `0x0900–0x097F` | `NotoSans-mr.ttf` |
| `bn` | Bengali (বাংলা) | Bengali | `0x0980–0x09FF` | `NotoSans-bn.ttf` |
| `gu` | Gujarati (ગુજરાતી) | Gujarati | `0x0A80–0x0AFF` | `NotoSans-gu.ttf` |
| `ta` | Tamil (தமிழ்) | Tamil | `0x0B80–0x0BFF` | `NotoSans-ta.ttf` |
| `te` | Telugu (తెలుగు) | Telugu | `0x0C00–0x0C7F` | `NotoSans-te.ttf`, `NotoSans-te-Bold.ttf` |
| `kn` | Kannada (ಕನ್ನಡ) | Kannada | `0x0C80–0x0CFF` | `NotoSans-kn.ttf` |
| `ml` | Malayalam (മലയാളം) | Malayalam | `0x0D00–0x0D7F` | `NotoSans-ml.ttf` |

### Multilingual Processing Mechanisms
- **Language Selection:** Selected by the user in `UploadPage.tsx`, `ViewerPage.tsx` (`CanvasViewportToolbar`), or `CommandPalette.tsx` (`⌘K`). No automatic language detection is implemented; language is explicitly chosen.
- **UI & Label Translation (`LABEL_TRANSLATIONS`):** `backend/app/services/multilingual_prompt_builder.py` stores pre-verified native strings for standard headings (`title_coverage`, `title_claims`, `title_qa`, `total_cover`, `sub_limit`, `additional`, `covered`, `not_covered`, `how_to_claim`, `step`, `cashless`, `reimbursement`).
- **Explanation Translation (`LLMEngine.translate`):** Uses a local LLM (`self._model`) if configured; otherwise uses dictionary-mapped section templates in `llm_engine.py` (lines 503–576) while retaining extracted numbers.
- **Script Purity Validation (`check_script_purity`):** Evaluates each word (ignoring numerals, currency symbols, policy IDs like `POL-1234`, and title-case proper nouns) and checks if `>=50%` of characters in the word fall within `SCRIPT_RANGES[language_code]`. If overall purity is `< 0.95` (95%), `LLMEngine.translate()` automatically falls back to English (`fallback_language="en"`).
- **Font Management & Text Wrapping (`multilingual_renderer.py`):** `get_unicode_font(language, size, bold)` caches loaded `ImageFont.FreeTypeFont` instances, checking `backend/fonts/NotoSans-{language}.ttf`, then `NotoSans-en.ttf`, then Windows system fonts (`Nirmala.ttf`, `arial.ttf`, `segoeui.ttf`), then `ImageFont.load_default()`. `wrap_text()` measures pixel widths with `font.getbbox()` to wrap text inside bento cards.

### Challenges of Generating Multilingual Text in Images
1. **Diffusion Model Text Garbling:** Diffusion models (FLUX.2, Lucid Origin) treat text as visual textures, frequently corrupting complex Indic conjuncts (matras/ligatures) and altering financial digits. PolicyVision AI solves this by instructing diffusion models to output **artwork with zero text** and delegating all text to Pillow.
2. **Complex Script Shaping:** Pillow's basic FreeType rendering may have limited complex-script shaping (ligature/vowel-sign positioning) without `raqm`/HarfBuzz compiled into Pillow.
3. **Hardcoded Flowchart Labels:** In `MultilingualRenderer._render_split_comparison_canvas()`, the claims flowchart body strings (Stages 01, 02, Path A, Path B, Stage 04) are currently hardcoded in English rather than dynamically localized from `plan.process_steps` or `LABEL_TRANSLATIONS`.

---

## Section 11: AI Image Generation Architecture

The visual generation pipeline is orchestrated by `backend/app/routers/generate.py` and `backend/app/services/image_generator.py`.

### A. Visual Information Extraction
- For **Coverage Visuals** (`POST /api/v1/generate/coverage-visual`), `generate.py` retrieves the top 5 passages (`"coverage limits inpatient benefits"`, `min_score=0.1`) and extracts `PolicyFields` via `llm_engine.extract_fields()`.
- For **Claims Visuals** (`POST /api/v1/generate/claims-visual`), `generate.py` retrieves the top 5 passages (`"claim procedure cashless reimbursement"`, `min_score=0.1`) and extracts `ClaimStep[]` via `llm_engine.extract_claim_steps()`.

### B. Visual Planning (`VisualPlanningEngine`)
`VisualPlanningEngine.plan_visual()` (`backend/app/services/visual_planning_engine.py`) determines:
- **Domain:** `_detect_domain()` classifies the policy as `motor`, `life`, `travel`, `property`, or `health`.
- **Composition Style:** `asymmetric_bento` for coverage overviews or `split_comparison` for claims workflows.
- **Content & Highlights:** Calls `_generate_plan_via_llm()` (Cloudflare `CF_PLANNER_MODEL` = `@cf/meta/llama-3.3-70b-instruct-fp8-fast` or Groq) to produce a `VisualPlan` with `hero_metric`, `sections` (up to 3 bento cards), `process_steps`, `decision_question`, `color_palette`, and `hero_artwork_prompt`. If the LLM is unavailable, `_synthesize_grounded_plan()` deterministically extracts currencies (`Rs.`, `INR`, `₹`, `$`), percentages, time periods, and up to 3 passage headings/snippets.

### C. Prompt Engineering (`DynamicImagePromptGenerator`)
`DynamicImagePromptGenerator.generate_image_prompt(plan)` (`backend/app/services/image_prompt_generator.py`) compiles:
- **Positive Prompt:** Combines `plan.hero_artwork_prompt`, `plan.art_direction`, `plan.color_palette` (`primary`, `accent`), object-focused isometric 3D diorama cues, studio softbox lighting, frosted glassmorphism materials, pale ice-blue-to-white backdrop, and strict **`no people, no faces, zero text, no letters, no numbers`**.
- **Negative Prompt:** Excludes `"blurry, noisy, low resolution, pixelated, distorted geometry, people, human faces, portraits, stock photo, text, letters, numbers, misspelled floating text, watermarks"`.
- *(Note: `VisualPromptBuilder` and `MultilingualPromptBuilder` also exist for Q&A visuals and `PolicyExtractionPipeline`.)*

### D. Image Generation Backends (`image_generator.py`)
`ImageGenerator` checks `settings.IMAGE_BACKEND` (default `"canvas"` in `config.py`; `"cloudflare"` in `.env`) and runs the Cloudflare Workers AI cascade when enabled:

| Backend / Model | Provider & Model ID | Invocation & Parameters | Strengths & Limitations |
|---|---|---|---|
| **Primary: FLUX.2 [dev]** | Cloudflare Workers AI: `@cf/black-forest-labs/flux-2-dev` | `httpx.post` (`multipart/form-data`, `width=1024`, `height=1024`, `steps=20`, 65s timeout) | Frontier 3D photorealism & lighting; requires `CF_ACCOUNT_ID` & `CF_API_TOKEN` |
| **Fallback 1: FLUX.2 [klein] 9B** | Cloudflare Workers AI: `@cf/black-forest-labs/flux-2-klein-9b` | `httpx.post` (`multipart/form-data`, `width=1024`, `height=1024`, 65s timeout) | Fast next-gen FLUX.2 fallback if primary fails |
| **Fallback 2: Lucid Origin** | Cloudflare Workers AI: `@cf/leonardo/lucid-origin` | `httpx.post` (JSON `prompt`, `width=1024`, `height=1024`, 45s timeout) | Prompt-responsive graphic/3D fallback |
| **Canvas Fallback** (`canvas` / offline) | Pure Pillow Vector Engine (`_draw_vector_protection_shield`) | Deterministic polygon shield & medical cross | Zero external APIs, instant, 100% reliable |

### E. Pillow Compositing & Typography (`MultilingualRenderer`)
`MultilingualRenderer.render_visual()` (`backend/app/services/multilingual_renderer.py`) creates a `1024×1024` RGB canvas (`#F4F7FB` cool-slate background) with soft ambient drop shadows (`_draw_shadow_card`), gradient headers (`_draw_gradient_rect`), pixel-width ellipsis fitting (`fit_text_ellipsis` to prevent mid-word clipping), and vector checkmark icons (`_draw_check_icon`, avoiding missing-glyph boxes):
- **Asymmetric Bento Layout (`_render_asymmetric_bento_canvas`)**: Draws the navy-to-indigo gradient header with a horizon accent stripe, left hero metric card (`hero_metric["value"]`, vector checkmark highlights, pre/post-hospitalization capsules), right unobstructed 3D artwork card (using `ImageOps.fit(..., Image.Resampling.LANCZOS)` so 1:1 diffusion artwork is never squashed, plus dynamic `model_label` badge in the footer strip), 3-column bottom policy cards with grounded verification strips, and regulatory footer.
- **Split Comparison Layout (`_render_split_comparison_canvas`)**: Draws gradient header (with aspect-fitted `104×78` artwork thumbnail and dynamic model badge), Stage 01, Stage 02, anti-aliased `IS NETWORK HOSPITAL?` capsule hub, branching Path A (Cashless) & Path B (Reimbursement) cards, Stage 04 settlement, and footer.

### F. Quality Evaluation (`VLMQualityEvaluator`)
`VLMQualityEvaluator.evaluate()` (`backend/app/services/vlm_quality_evaluator.py`) runs a **2-attempt bounded self-correction loop** (`threshold = 0.70`):
1. **Real VLM Evaluation (`_evaluate_via_vlm`)**: If `CF_ACCOUNT_ID` and `CF_API_TOKEN` are set, resizes the PNG to `512×512` JPEG base64 and calls Cloudflare `CF_VISION_MODEL` (`@cf/meta/llama-4-scout-17b-16e-instruct`) via multimodal `messages` (`image_url`) to score `visual_richness` (25%), `policy_relevance` (30%), `typography_readability` (25%), and `composition_balance` (20%).
2. **Perceptual Metric Fallback (`_evaluate_via_perceptual_metrics`)**: If Cloudflare is unavailable, evaluates:
   - Resolution (`>= 1024×1024`) and aspect ratio (`~1:1`).
   - Edge sharpness via `ImageFilter.FIND_EDGES` + `ImageStat.Stat.mean` (proxy for crisp typography/borders).
   - 4-quadrant RGB color variance (ensures non-empty, balanced visual distribution).
   - `VisualPlan` completeness (`len(plan.sections) >= 2` and `hero_metric` present).
3. **Self-Correction:** If `quality_score < 0.70` on attempt 1, updates `plan.color_palette["primary"] = "#0F172A"` and re-renders.

### G. Image Output & Storage
- **Dimensions & DPI:** Minimum `1024×1024` pixels (validated by `validate_resolution()`), saved as PNG at `dpi=(150, 150)`.
- **Storage:** Written to `backend/file_cache/sessions/{session_id}/{image_id}.png`.
- **Download:** Served via `GET /api/v1/export/image/{image_id}` (embedding `PngInfo` metadata: `policy_document_name`, `policy_identifier`, `generation_timestamp_utc`) or bundled in `POST /api/v1/export/session-zip`.

```mermaid
flowchart TD
    START["Visual Request (coverage / claims / qa_answer)"] --> VP["VisualPlanningEngine.plan_visual()<br/>(CF Llama-3.3-70B / Groq / Grounded Heuristic)"]
    VP --> IPG["DynamicImagePromptGenerator<br/>(3D Studio Prompt + 'no people, zero text' + Negative)"]
    IPG --> DIFF{"IMAGE_BACKEND & CF Credentials?"}
    DIFF -->|"cloudflare"| CF["CF FLUX.2 [dev] → FLUX.2 [klein] 9B → Lucid Origin"]
    DIFF -->|"canvas / Fallback"| VEC["Pillow Vector Shield Fallback"]
    CF --> MR["MultilingualRenderer (Pillow)<br/>1024x1024 Shadow Bento/Flowchart + ImageOps.fit + Noto Sans"]
    VEC --> MR
    MR --> RES["validate_resolution() >= 1024x1024"]
    RES --> VLM{"VLMQualityEvaluator<br/>CF Llama-4-Scout OR Perceptual Metrics"}
    VLM -->|"Score >= 0.70 or Attempt 2"| SAVE["Save PNG (150 DPI) to file_cache/sessions/{sid}/"]
    VLM -->|"Score < 0.70 & Attempt 1"| FIX["Adjust primary=#0F172A & Re-render"]
    FIX --> MR
```

---

## Section 12: End-to-End User Workflows

### Workflow A: Uploading an Insurance Policy
1. User navigates to **Policy Ingestion** (`UploadPage.tsx`), selects PDF (or enters 50–5,000 chars text), chooses language & style, and clicks **Orchestrate Visual Synthesis**.
2. Frontend calls `POST /api/v1/documents/upload` (or `/text`). Backend parses PDF, chunks it, builds `BAAI/bge-m3` (or fallback) embeddings + `BM25Index`, and marks `index_status: "ready"`.
3. Frontend calls `POST /api/v1/generate/explanation`, receives the 3-section summary, citations, and verifications.
4. Frontend triggers `POST /api/v1/generate/coverage-visual` and `POST /api/v1/generate/claims-visual`, polls `GET /api/v1/generate/status/{task_id}` every 800ms (up to 25 attempts), and transitions to `ViewerPage.tsx`.

### Workflow B: Asking a Question
1. User opens **Policy Intelligence** (`QAPage.tsx`) and submits a question.
2. Frontend calls `POST /api/v1/qa/ask`.
3. `QAEngine` retrieves top-5 chunks (`min_score=0.35`) via Hybrid RAG, generates a grounded answer via `LLMEngine` (Groq or passage fallback), updates 10-slot FIFO `qa_history`, and optionally spawns an async `qa_answer` visual task.
4. Frontend displays the answer and clickable citation cards (section heading, page number, match %, passage snippet).

### Workflow C: Generating an Infographic (`coverage`)
1. Triggered during upload or when switching styles/languages in `ViewerPage.tsx`.
2. `generate.py` submits `_task_worker` to `ThreadPoolExecutor(max_workers=4)`: retrieves 5 coverage passages → extracts `PolicyFields` → builds `VisualPlan` (`asymmetric_bento`) → compiles diffusion prompt → optionally generates 3D hero art → renders 1024×1024 PNG via `MultilingualRenderer` → runs `VLMQualityEvaluator` → saves to `file_cache`.

### Workflow D: Generating a Claims Flowchart (`claims`)
1. Triggered via `POST /api/v1/generate/claims-visual`.
2. `generate.py` retrieves 5 claim passages → `llm_engine.extract_claim_steps()` → `visual_planner.plan_visual(visual_type="claims")` (`split_comparison`) → `MultilingualRenderer._render_split_comparison_canvas()` draws Stage 01, Stage 02, `IS NETWORK HOSPITAL?` decision diamond, Cashless vs. Reimbursement paths, and Stage 04 settlement.

### Workflow E: Multilingual Generation
1. User selects one of 9 languages (`en`, `hi`, `ta`, `te`, `kn`, `ml`, `bn`, `mr`, `gu`) in `UploadPage.tsx`, `CanvasViewportToolbar`, or `CommandPalette`.
2. `LLMEngine.simplify()` invokes `translate()`, validating `check_script_purity() >= 0.95` (falling back to English if below threshold).
3. `MultilingualRenderer` loads `backend/fonts/NotoSans-{lang}.ttf` to render Indic glyphs onto the 1024×1024 PNG.

```mermaid
flowchart LR
    A["1. Upload PDF / Text<br/>(/documents/upload)"] --> B["2. Hybrid RAG Index<br/>(bge-m3 + BM25)"]
    B --> C["3. Simplified Summary<br/>(/generate/explanation)"]
    B --> D["4. Coverage & Claims Visuals<br/>(/generate/*-visual + Poll)"]
    B --> E["5. Policy Q&A Chat<br/>(/qa/ask)"]
    C --> F["6. Viewer & Inspector<br/>(ViewerPage.tsx)"]
    D --> F
    F --> G["7. Export PNG / ZIP<br/>(/export/image, /session-zip)"]
```

---

## Section 13: Backend Architecture

The backend is built with **FastAPI** (`backend/app/main.py`) using a modular **Router → Service → Model** architecture.

### Key Architectural Patterns
- **Entry Point (`backend/app/main.py`):** Configures CORS (`allow_origins=["*"]`), HTTP `session_middleware` (cookie + `X-Session-ID` UUID resolution), startup font pre-loading (`load_noto_fonts`), `/health` endpoint, and registers 6 routers under `/api/v1`.
- **Configuration (`backend/app/config.py`):** `Settings(BaseSettings)` loads `.env` and defines file limits (`50 MB`, `100 pages`), timeouts (`60s` PDF, `30s` index, `120s` extraction, `15s` simplify, `20s` translate, `10s` QA, `90s` image, `30s` ZIP), and backend flags.
- **Asynchronous Processing:** FastAPI `async def` route handlers offload CPU/network-heavy work to `concurrent.futures.ThreadPoolExecutor` (with per-stage timeouts or background `task_id` polling).
- **Error Handling & Standard Envelope:** All JSON endpoints return `APIResponse[T]` (`success`, `data`, `error: APIError(code, message, retryable)`, `request_id`). Custom exceptions (`DocumentProcessingError`, `IndexingError`, `LLMTimeoutError`, `ImageGenerationError`, `ExportError`) map to structured error codes.
- **Logging:** Standard Python `logging.getLogger(...)` across `rag_pipeline`, `llm_engine`, `image_generator`, `visual_planning_engine`, and `vlm_quality_evaluator`.

### Backend Folder Structure
```text
backend/
├── requirements.txt                  # Python dependencies
├── fonts/                            # NotoSans-{hi,ta,te,kn,ml,bn,mr,gu}.ttf
├── chroma_data/                      # ChromaDB PersistentClient storage
├── file_cache/sessions/{sid}/        # Generated 1024x1024 PNGs per session
├── app/
│   ├── main.py                       # FastAPI app, CORS, session middleware, router registration
│   ├── config.py                     # Pydantic BaseSettings & timeouts
│   ├── models.py                     # Dataclasses, Enums (VisualStyle), APIResponse, Exceptions
│   ├── routers/
│   │   ├── auth.py                   # Demo in-memory login, register, me, logout
│   │   ├── documents.py              # /upload, /text, /status
│   │   ├── generate.py               # /explanation, /coverage-visual, /claims-visual, /status/{id}
│   │   ├── qa.py                     # /ask, /history (GET/DELETE)
│   │   ├── export.py                 # /image/{id} PNG stream, /session-zip archive
│   │   └── session.py                # /session (GET/DELETE)
│   ├── services/
│   │   ├── document_processor.py     # PyMuPDF/pymupdf4llm parser + TextPreprocessor
│   │   ├── rag_pipeline.py           # Hybrid RAG (BM25Index, QueryExpander, bge-m3, RRF, Reranker)
│   │   ├── llm_engine.py             # Groq / local LLM / heuristic extraction, simplify, QA, translate
│   │   ├── pdf_pipeline.py           # PolicyExtractionPipeline (unified 7-stage orchestrator)
│   │   ├── qa_engine.py              # Multi-turn Q&A + auto-visual trigger
│   │   ├── session_manager.py        # In-memory session store, 4h/30m TTL, 10-msg FIFO
│   │   ├── visual_planning_engine.py # Domain detection + LLM/heuristic VisualPlan synthesis
│   │   ├── image_prompt_generator.py # DynamicImagePromptGenerator (diffusion briefs)
│   │   ├── visual_prompt_builder.py  # Legacy/QA prompt builder + FLUX/Ideogram/MJ compilers
│   │   ├── multilingual_prompt_builder.py # LABEL_TRANSLATIONS + multilingual overlays
│   │   ├── multilingual_renderer.py  # Pillow 1024x1024 bento & flowchart renderer
│   │   ├── image_generator.py        # Diffusion backends + Pillow + VLM quality loop
│   │   ├── vlm_quality_evaluator.py  # CF Llama-4-Scout + perceptual metric fallback
│   │   └── export_service.py         # PNG metadata embedding, ReportLab PDF, ZIP bundler
│   └── utils/
│       └── language_utils.py         # SCRIPT_RANGES, check_script_purity(), load_noto_fonts()
└── tests/                            # 12 Pytest + Hypothesis test suites
```

---

## Section 14: Frontend Architecture

The frontend is a **React 18 + TypeScript + Tailwind CSS** SPA bundled by **Vite** (`frontend/src/`).

### Key Architectural Details
- **Routing & State Management:** `App.tsx` manages navigation via React `useState<AppView>` (no external router library), switching between public pages (`home`, `platform`, `for_teams`, `about`), `auth`, and studio views (`upload`, `viewer`, `qa`, `export`). Global state (`user`, `documentName`, `selectedLanguage`, `selectedStyle`, `isCommandPaletteOpen`, `isCitationDrawerOpen`) is held in `AppContent` and passed via props.
- **API Integration (`frontend/src/api/client.ts`):** Singleton `apiClient` wraps `fetch('/api/v1/...')` with `credentials: 'include'` (for session cookies), `Authorization: Bearer <token>` from `localStorage`/`sessionStorage`, and an `onSessionExpired` 401 callback.
- **Studio Pages:**
  - `UploadPage.tsx`: Drag-and-drop PDF dropzone, 1-click IRDAI sample policy loaders (`Care_Optima_Health_Insurance_Policy.pdf`, `Star_Comprehensive_Family_Health_Policy.pdf`), free-text mode (50–5000 chars), 9-language selector, 3-style selector, and progress HUD polling visual tasks.
  - `ViewerPage.tsx`: Split-pane workbench with `PolicyMetricsRibbon`, `CanvasViewportToolbar` (zoom, language switch, compare mode via `PolicyDiffSlider`, lightbox), 1024×1024 image viewport, and right inspector tabs (`Summary`, `Citations` via `ClauseSnippetCard`, `Workflow` via `ClaimsTimelineStepper`).
  - `QAPage.tsx`: Chat interface with `PromptSuggestionChips`, optimistic message rendering, inline citation blocks, and 10-slot FIFO / 30-min notice.
  - `ExportPage.tsx`: Individual 150 DPI PNG downloads and `.ZIP` bundle download with 3-retry error handling.
- **Global Utilities:** `CommandPalette.tsx` (`⌘K` / `Ctrl+K`), `ClauseCitationDrawer.tsx`, `SessionBanner.tsx`, `SerkoToast.tsx`, `CustomCursor.tsx`.

### Frontend Folder Structure
```text
frontend/src/
├── main.tsx                          # ReactDOM root mount
├── App.tsx                           # View router, global state, studio shell
├── index.css                         # Tailwind directives & custom utility classes
├── api/
│   └── client.ts                     # Typed APIClient (/api/v1/*)
├── components/
│   ├── AppSidebar.tsx                # 220px studio navigation rail
│   ├── WorkspaceTopBar.tsx           # Top bar with active doc, language, ⌘K trigger
│   ├── WorkspaceHeader.tsx           # Studio header component
│   ├── Navbar.tsx                    # Public website navigation bar
│   ├── BrandLogo.tsx                 # SVG mark & wordmark
│   ├── CommandPalette.tsx            # ⌘K quick navigation & language switcher
│   ├── ClauseCitationDrawer.tsx      # Slide-over IRDAI clause citation inspector
│   ├── ClaimsTimelineStepper.tsx     # Interactive claims timeline UI
│   ├── PolicyDiffSlider.tsx          # Before/After policy wording vs. visual slider
│   ├── SerkoHeroGlobe.tsx            # Landing page hero visual component
│   ├── SerkoToast.tsx                # Toast notification provider
│   ├── SessionBanner.tsx             # 4-hour session expiry alert banner
│   ├── CustomCursor.tsx              # Kinetic custom cursor
│   ├── citations/ClauseSnippetCard.tsx
│   ├── qa/PromptSuggestionChips.tsx
│   └── studio/
│       ├── CanvasViewportToolbar.tsx # Zoom, language, compare, lightbox, export bar
│       └── PolicyMetricsRibbon.tsx   # Summary metrics ribbon
└── pages/
    ├── LandingPage.tsx, PlatformPage.tsx, ForTeamsPage.tsx, AboutPage.tsx
    ├── AuthPage.tsx                  # Login / Register UI
    ├── UploadPage.tsx                # PDF / Text ingestion & orchestration
    ├── ViewerPage.tsx                # Visual studio & summary/citation inspector
    ├── QAPage.tsx                    # Conversational RAG chatbot
    └── ExportPage.tsx                # PNG & ZIP bundle export
```

---

## Section 15: API Documentation

All API routes are prefixed with `/api/v1` (except `/health`). Every JSON endpoint returns `APIResponse[T]`.

| Method | Endpoint | Purpose | Request | Response |
|---|---|---|---|---|
| `GET` | `/health` | Service health check | None | `{status, app, version}` |
| `POST` | `/api/v1/auth/login` | Demo user login | `{email, password, remember_me}` | `APIResponse<AuthResult>` (`token`, `user`) |
| `POST` | `/api/v1/auth/register` | Register demo user (pw >= 6 chars) | `{name, email, password, organization?, role?}` | `APIResponse<AuthResult>` |
| `GET` | `/api/v1/auth/me` | Get current user profile | `Authorization: Bearer <token>` | `APIResponse<UserProfile>` |
| `POST` | `/api/v1/auth/logout` | Invalidate active token | `Authorization: Bearer <token>` | `APIResponse<{message}>` |
| `POST` | `/api/v1/documents/upload` | Upload & index policy PDF | `multipart/form-data` (`file`) | `APIResponse<{session_id, document_name, page_count, index_status}>` |
| `POST` | `/api/v1/documents/text` | Submit & index policy text | `{text (1..10000), language}` | `APIResponse<{session_id, character_count, index_status}>` |
| `GET` | `/api/v1/documents/status` | Get current document index status | Session cookie | `APIResponse<{filename, page_count, index_status}>` |
| `POST` | `/api/v1/generate/explanation` | Generate 3-section summary + verify | `{language, style}` | `APIResponse<{explanation, citations, verifications}>` |
| `POST` | `/api/v1/generate/coverage-visual` | Start async coverage infographic job | `{style, language}` | `APIResponse<{task_id, status: "pending"}>` |
| `POST` | `/api/v1/generate/claims-visual` | Start async claims flowchart job | `{style, language}` | `APIResponse<{task_id, status: "pending"}>` |
| `GET` | `/api/v1/generate/status/{task_id}` | Poll async visual task status | Path `task_id` | `APIResponse<{status, result?, error?}>` |
| `POST` | `/api/v1/qa/ask` | Ask policy question (RAG + Q&A) | `{question (1..1000), style, language}` | `APIResponse<{answer, citations, visual_task_id, no_content_message}>` |
| `GET` | `/api/v1/qa/history` | Fetch session Q&A history | Session cookie | `APIResponse<{history: QAMessage[]}>` |
| `DELETE` | `/api/v1/qa/history` | Clear session Q&A history | Session cookie | `APIResponse<{cleared: true}>` |
| `GET` | `/api/v1/export/image/{image_id}` | Download 150 DPI PNG with metadata | Path `image_id` | Binary `image/png` (`Content-Disposition: inline`) |
| `POST` | `/api/v1/export/session-zip` | Download ZIP (PNGs + PDF + manifest) | Session cookie | Binary `application/zip` (`attachment`) |
| `GET` | `/api/v1/session` | Get or create session state | Session cookie | `APIResponse<SessionDict>` |
| `DELETE` | `/api/v1/session` | Delete/reset current session | Session cookie | `APIResponse<{deleted: true}>` |

### Key Endpoint Details
- **`POST /api/v1/documents/upload`**: Validates `.pdf`, `<= 50 MB`, `<= 100 pages`, non-encrypted (`DocumentProcessor.process_pdf`), indexes into `rag_pipeline.index_document()`. Errors: `UNSUPPORTED_FORMAT`, `FILE_TOO_LARGE`, `CORRUPTED_PDF`, `PASSWORD_PROTECTED`, `PAGE_LIMIT_EXCEEDED`, `PROCESSING_TIMEOUT`, `INDEX_TIMEOUT`, `INDEX_FAILED`.
- **`POST /api/v1/generate/explanation`**: Requires `session["policy_document"]` (`NO_DOCUMENT` otherwise). Calls `rag_pipeline.retrieve(top_k=8, min_score=0.1)` → `llm_engine.extract_fields()` → `llm_engine.simplify()` → `rag_pipeline.verify_statements()`.
- **`POST /api/v1/generate/coverage-visual` & `claims-visual`**: Submits background worker to `ThreadPoolExecutor(max_workers=4)`, returning `task_id` immediately. Errors in worker set `tasks[task_id] = {"status": "failed", "error": ...}`.

---

## Section 16: Data Flow and Internal Communication

```mermaid
flowchart LR
    FE["Frontend (React)"] <-->|"JSON / Multipart / PNG / ZIP<br/>(/api/v1 + session_id cookie)"| BE["FastAPI Routers"]
    BE -->|"bytes / text"| DP["DocumentProcessor"]
    DP -->|"ProcessedDocument<br/>(DocumentChunk[])"| RAG["RAGPipeline"]
    RAG <-->|"batch texts / float[][]"| EMB["bge-m3 / SimpleEmbedder"]
    RAG -->|"upsert chunks + vectors"| CHROMA[("ChromaDB<br/>(backend/chroma_data)")]
    RAG -->|"store & query"| MEM[("In-Memory Store<br/>+ BM25Index")]
    RAG -->|"RetrievedPassage[]"| LLM["LLMEngine"]
    LLM <-->|"HTTPS JSON (httpx)"| GROQ["Groq API<br/>(Qwen3.8-27B)"]
    LLM -->|"SimplifiedExplanation"| VER["verify_statements()"]
    VER <-->|"top-1 retrieval"| RAG
    BE -->|"passages + fields/steps"| VP["VisualPlanningEngine"]
    VP <-->|"HTTPS JSON (httpx)"| CF_LLM["CF Llama-3.3-70B / Groq"]
    VP -->|"VisualPlan"| IG["ImageGenerator"]
    IG <-->|"HTTPS multipart/JSON"| DIFF["CF FLUX.2 [dev] / klein-9b / Lucid Origin"]
    IG -->|"Image + VisualPlan"| MR["MultilingualRenderer (Pillow)"]
    MR -->|"1024x1024 PNG"| VLM["VLMQualityEvaluator"]
    VLM <-->|"512x512 JPEG (optional)"| CF_VLM["CF Llama-4-Scout"]
    IG -->|"write PNG"| DISK[("file_cache/sessions/{sid}/")]
    DISK -->|"read PNG"| EXP["ExportService"]
    EXP -->|"PNG / ZIP"| FE
```

---

## Section 17: Security and Reliability

### Implemented Safeguards
1. **File & Input Validation:**
   - PDF extension check (`.pdf`), `50 MB` size cap, `100` page cap, password-protected PDF rejection (`doc.needs_pass`), and corrupted PDF handling.
   - Free-text bounds (`50–5,000` chars in `DocumentProcessor`, `1–10,000` in Pydantic `TextInputRequest`), Q&A question bounds (`1–1,000` chars).
2. **Secret Management:** API keys (`GROQ_API_KEY`, `CF_API_TOKEN`) are loaded from environment variables / `.env` via `pydantic-settings` and never hardcoded in source files.
3. **Session Cookies & Isolation:** `session_middleware` issues `httponly=True`, `samesite="lax"` cookies; RAG stores (`_store[session_id]`, `_bm25_store[session_id]`, ChromaDB `sess_{session_id}`), and `file_cache/sessions/{session_id}/` are isolated per `session_id`.
4. **Inactivity Expiry:** `SessionManager` purges sessions after 4 hours of inactivity and clears `qa_history` after 30 minutes of Q&A inactivity.
5. **Hard Timeouts & Provider Fallbacks:** Every heavy stage runs inside `ThreadPoolExecutor` with explicit timeouts (`60s` PDF, `30s` index, `120s` extract, `15s` simplify, `20s` translate, `10s` QA, `120s` image, `30s` ZIP). Multi-model Groq fallback, `SimpleSemanticEmbedder` fallback, heuristic LLM fallback, multi-model Cloudflare diffusion cascade + Pillow vector shield fallback, and perceptual quality fallback ensure graceful degradation.

### Missing Safeguards / Known Security Gaps
- **Demo-Only Authentication (`backend/app/routers/auth.py`):** Passwords use unsalted SHA-256 (`hashlib.sha256`), `USERS_DB` and `ACTIVE_TOKENS` are in-memory dictionaries, `/login` auto-provisions unknown emails as guest accounts, and `/me` falls back to `demo@policyvision.ai` if the token is missing/invalid.
- **Unauthenticated Core Endpoints:** `documents`, `generate`, `qa`, `export`, and `session` routers rely solely on `session_id` cookies/headers and do not enforce `Authorization` token verification.
- **Permissive CORS:** `main.py` sets `allow_origins=["*"]` with `allow_credentials=True`.
- **No Rate Limiting:** No request rate-limiting middleware is configured.

---

## Section 18: Performance and Optimization

Actual optimizations implemented in the codebase:
1. **In-Memory Query Cache (`RAGPipeline._query_cache`):** Caches retrieval results per `session_id` keyed by `f"{query.strip().lower()}::{top_k}::{threshold}"`.
2. **Batch Embedding Generation:** `RAGPipeline._compute_embeddings(texts)` encodes all document chunks in a single batch call during indexing.
3. **In-Memory Retrieval + Pure-Python BM25:** `RAGPipeline.retrieve()` queries in-memory `self._store[session_id]` and `BM25Index` (avoiding disk I/O round-trips during search) and limits `FastCrossReranker` to the top 25 RRF candidates.
4. **Async Background Visual Generation:** `generate.py` and `qa_engine.py` offload 1024×1024 image generation to `ThreadPoolExecutor(max_workers=4)`, returning `task_id` immediately so HTTP requests do not block.
5. **Font Caching (`_FONT_CACHE`):** `multilingual_renderer.py` caches loaded `ImageFont.FreeTypeFont` objects by `(language, size, bold)` to avoid repeated disk reads.
6. **Lightweight Fallbacks:** `SimpleSemanticEmbedder` (128-dim hashed subwords) avoids PyTorch/GPU memory overhead when `sentence-transformers` is not loaded.

---

## Section 19: Limitations and Future Improvements

### Current Implementation Limitations
1. **In-Memory Session & Auth Storage:** `SessionManager` and `auth.py` store state in Python dicts; server restarts wipe all sessions (Redis is in `requirements.txt` and `config.py` but not implemented).
2. **Q&A Conversation History Not Passed to Groq Prompt:** `QAEngine` maintains a 10-message FIFO history and passes it to `LLMEngine.answer_question()`, but `answer_question()` does not include prior turns in the Groq `messages` payload.
3. **Rule-Based Simplification & Dictionary Translation on Groq Backend:** `LLMEngine._simplify_worker()` builds the 3-section summary deterministically rather than via Groq, and `LLMEngine.translate()` only invokes an LLM if a local `self._model` (`llama_cpp`/`transformers`) is loaded—otherwise using static dictionary templates for the 8 Indian languages.
4. **Hardcoded English Text in Claims Flowchart Renderer:** `MultilingualRenderer._render_split_comparison_canvas()` renders fixed English strings for Stages 01, 02, Path A, Path B, and Stage 04 instead of rendering `plan.process_steps` or `LABEL_TRANSLATIONS`.
5. **Pass 2 Table Pipe Stripping:** `TextPreprocessor.clean_text_for_rag()` strips `|` characters before Pass 2 checks `elif "|" in stripped:`, limiting `table_row` chunk tagging during PDF parsing.
6. **Unused Declared Dependencies:** `langchain`, `langchain-community`, `jinja2`, and `redis` are in `requirements.txt` but unused in `backend/app/`.

### Proposed Future Improvements
- Implement `RedisSessionManager` in `session_manager.py` when `SESSION_BACKEND=redis`.
- Inject `conversation_history` (last 4–6 turns) and target `language` instructions into `LLMEngine.answer_question()` and `LLMEngine.translate()` via `_call_groq()`.
- Refactor `_render_split_comparison_canvas()` to dynamically render `plan.process_steps` in the target language.
- Preserve Markdown table pipes until after Pass 2 `table_row` classification in `DocumentProcessor`.
- Enforce JWT/session-bound authentication and restrict CORS origins for production deployment.

---

## Section 20: Project Execution Guide

### Prerequisites
- **Python:** 3.11+
- **Node.js:** 18+ or 20+ (with `npm`)
- **Optional:** Docker & Docker Compose; `NotoSans-*.ttf` fonts in `backend/fonts/` (already present for 8 Indic languages).

### 1. Backend Installation
```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
# source venv/bin/activate
pip install -r requirements.txt
```

### 2. Environment Variable Setup
Create `backend/.env` (never commit real keys):
```env
LLM_BACKEND=groq            # Options: groq, heuristic, llama_cpp, transformers
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=qwen/qwen3.8-27b

IMAGE_BACKEND=cloudflare    # Options: cloudflare, canvas
CF_ACCOUNT_ID=your_cloudflare_account_id
CF_API_TOKEN=your_cloudflare_api_token
CF_IMAGE_MODEL=@cf/black-forest-labs/flux-2-dev
CF_PLANNER_MODEL=@cf/meta/llama-3.3-70b-instruct-fp8-fast
CF_VISION_MODEL=@cf/meta/llama-4-scout-17b-16e-instruct
```

### 3. Vector Database & Storage
No external database server is required. `backend/chroma_data/` and `backend/file_cache/` are created automatically on startup.

### 4. Frontend Installation
```bash
cd frontend
npm install
```

### 5. Running the Application Locally
- **Option A — Windows One-Click Script:** Run `start_app.bat` from the repository root.
- **Option B — Manual Start:**
  - **Backend:**
    ```bash
    cd backend
    uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
    ```
    API docs: `http://127.0.0.1:8000/docs`
  - **Frontend:**
    ```bash
    cd frontend
    npm run dev
    ```
    App UI: `http://localhost:3000`
- **Option C — Docker Compose:**
  ```bash
  docker-compose up --build
  ```

### 6. Running Tests
```bash
cd backend
pytest -v
```

### Troubleshooting Common Errors
- **Backend unreachable (`CONNECTION_ERROR`):** Ensure Uvicorn is running on `127.0.0.1:8000` (Vite proxies `/api` to `http://127.0.0.1:8000`).
- **Slow first startup / `bge-m3` download:** `BAAI/bge-m3` (~2.2 GB) downloads on first `SentenceTransformer` load; if offline, `RAGPipeline` automatically falls back to `SimpleSemanticEmbedder`.
- **Groq / Cloudflare errors:** If API keys are missing or rate-limited, `LLMEngine` falls back to heuristic extraction and `ImageGenerator` falls back to the Pillow vector canvas.

---

## Section 21: Viva and Technical Interview Preparation

1. **Why did you implement Hybrid RAG instead of just dense vector search?**  
   *Answer:* Insurance policies rely heavily on exact numbers (`₹15,00,000`, `36 months`, `1%`) and IRDAI terms (`PED`, `TPA`, `NCB`). Dense embeddings capture semantic meaning (e.g., "hospital stay" ↔ "inpatient"), while `BM25Index` (`rag_pipeline.py`) captures exact tokens and currency figures. Combining both improves recall and precision.

2. **How does Reciprocal Rank Fusion (RRF) work in your code?**  
   *Answer:* In `RAGPipeline.retrieve()`, chunks are ranked separately by dense cosine similarity (`dense_rank_map`) and sparse BM25 score (`bm25_rank_map`). They are combined using `0.55 / (60 + dense_rank) + 0.45 / (60 + bm25_rank)` (`k_rrf = 60`), and the top 25 candidates pass to `FastCrossReranker`.

3. **Why did you choose `BAAI/bge-m3` as the embedding model?**  
   *Answer:* `bge-m3` supports 100+ languages (crucial for English + 8 Indian languages) and long contexts up to 8192 tokens, with a fast pure-Python `SimpleSemanticEmbedder` fallback if PyTorch/`bge-m3` isn't available.

4. **What are embeddings, and how is similarity calculated?**  
   *Answer:* Embeddings are dense numerical vectors representing semantic meaning. In `RAGPipeline._compute_embeddings()`, vectors are L2-normalized (`normalize_embeddings=True`), so `_cosine_similarity()` computes their dot product clamped to `[0.0, 1.0]`.

5. **What is chunking, and how does your chunker work?**  
   *Answer:* Chunking splits large documents into retrieval-sized pieces. `RAGPipeline._chunk_document()` uses hierarchical parent-child chunking: it groups by `section_heading`, stores `parent_text`, keeps `table_row` items atomic, and splits long sections at `chunk_size=512` words with `chunk_overlap=64` words.

6. **Why do we need an LLM in this pipeline?**  
   *Answer:* Rule-based regex alone cannot reliably map varied policy layouts into structured `PolicyFields` JSON, synthesize natural Q&A answers, or design domain-specific `VisualPlan` layouts (`VisualPlanningEngine`).

7. **What is hallucination, and how does PolicyVision AI prevent it?**  
   *Answer:* Hallucination is generating ungrounded or fabricated claims. We mitigate it via: (a) `min_score=0.35` retrieval thresholding in `QAEngine.ask()` (refusing to answer if no passage matches), (b) `rag_pipeline.verify_statements()` on simplified summaries, (c) numeric preservation in `LLMEngine._simplify_worker()`, and (d) deterministic Pillow rendering of numbers.

8. **How does the chatbot maintain context?**  
   *Answer:* `SessionManager.add_qa_message()` stores up to 10 messages in `session["qa_history"]` with FIFO eviction and a 30-minute inactivity purge. *(Note: In the current implementation, `answer_question()` receives `conversation_history` as a parameter but only sends retrieved passages and the current question to Groq.)*

9. **Why use multiple image-generation backends and Pillow?**  
   *Answer:* Diffusion models (Cloudflare `FLUX.2 [dev]`, `FLUX.2 [klein] 9B`, `Lucid Origin`) excel at 3D artwork, while pure diffusion models are unreliable at rendering exact numbers and Indic scripts (garbling matras/digits). Therefore, `DynamicImagePromptGenerator` instructs diffusion models to output `zero text`, and `MultilingualRenderer` (Pillow + Noto Sans) deterministically composites crisp 1024×1024 (150 DPI) typography and layouts.

10. **What happens internally right after a user uploads a PDF?**  
    *Answer:* `POST /api/v1/documents/upload` validates `.pdf` and `<=50 MB`, sets `index_status="indexing"`, parses pages with `PyMuPDF`/`pymupdf4llm`, strips running headers/footers via `TextPreprocessor`, chunks by section (`512` words), builds `bge-m3` embeddings + `BM25Index`, stores them in memory & ChromaDB, and marks `index_status="ready"`.
