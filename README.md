# Local Privacy-First RAG Assistant

A Retrieval-Augmented Generation (RAG) assistant that runs **100% locally** on a laptop CPU — no cloud APIs, no data leaving the machine. It answers questions about a PDF document using a small quantized LLM, and cites the pages it used.

The long-term goal of the project is not just to build a RAG system, but to **measure** how well it works: comparing chunking strategies with automatic evaluation (retrieval metrics + LLM-as-a-judge faithfulness).

> **Status:** Phase 1 (working end-to-end RAG pipeline) is complete. Evaluation and chunking-strategy comparison are in progress — see [Roadmap](#roadmap).

---

## How it works

```
PDF ──► clean pages ──► structural chunks ──► embeddings ──► vector store
                                                                  │
question ──► embedding ──► top-k similar chunks ──► prompt ──► local LLM ──► answer + sources
```

1. **Extraction & cleaning** – text is extracted page by page; running headers, page footers, "continued on next page" markers and typographic ligatures (`ﬁ` → `fi`) are removed. Footnotes are kept, since they contain real content.
2. **Labeling** – every line is tagged with its page, chapter and section, using the PDF's table of contents and by detecting section-heading lines in the text.
3. **Structural chunking** – lines are grouped into chunks of up to ~2000 characters. A chunk is always closed at a chapter boundary, and at a section boundary (unless the chunk is too small, e.g. a lone chapter title, in which case it continues into the first section). Chunks split by size keep a 2-line overlap.
4. **Embeddings** – each chunk is embedded with `nomic-embed-text`, using the model's task prefixes (`search_document:` / `search_query:`).
5. **Retrieval** – cosine similarity between the question and all chunks; top-k = 3. Implemented twice: by hand with NumPy, and with ChromaDB.
6. **Generation** – the retrieved chunks are passed as context to a local LLM, with instructions to answer only from the context and to say *"I don't know"* when the answer is not there.

## Tech stack

| Component | Choice |
|---|---|
| LLM | Qwen3.5-2B, Q4 quantization (GGUF), served by **Ollama** |
| Embeddings | `nomic-embed-text` (768 dimensions) |
| PDF parsing | PyMuPDF |
| Vector store | ChromaDB (persistent, cosine) + a hand-written NumPy version |
| Corpus | *Python Tutorial, Release 3.7* (Python Software Foundation) |

**Hardware:** Intel i7-8650U (4 cores, laptop CPU), 16 GB DDR4-2400, no dedicated GPU — everything runs on CPU, inside WSL2.

## Results so far (Phase 1)

| Metric | Result |
|---|---|
| Corpus after cleaning | 114 pages → 167 chunks (avg. 1548 chars, max 1999) |
| Retrieval hit@1 on hand-checked questions | 9/9 questions answerable from the document |
| Refusal on an out-of-scope question | correct ("I don't know based on the provided context") |
| NumPy vs ChromaDB retrieval | identical top-3 on 6/6 test questions, same scores |
| Prompt reading speed (CPU) | ~45–60 tokens/s |
| Answer time per question | ~20–40 s (dominated by reading the prompt) |

Observed failure modes worth measuring at scale:
- **Wrong page citation** with a correct answer (the model cited page 23 while the information was on pages 24–25).
- **Subtle distortion**: correct facts from the context applied to the wrong subject (behaviour of `while` loops attributed to `for` loops).

These are the reasons the next phases focus on systematic evaluation.

## Project structure

```
proiect_rag/
├── input/            # source PDF and test texts
├── json/             # pagini.json (cleaned pages), chunkuri.json (chunks)
├── output/           # vectori.npy (chunk embeddings)
├── database/         # ChromaDB persistent storage
├── src/
│   ├── config.py             # all file paths, in one place
│   ├── prelucrare_pdf.py     # PDF → cleaned, labeled pages
│   ├── chunking.py           # pages → structural chunks
│   ├── embading.py           # chunks → embeddings (batched)
│   ├── indexare_chroma.py    # embeddings → ChromaDB collection
│   └── cautare.py            # retrieval + generation, interactive CLI
└── tests/
    └── comparatie_cautari.py # NumPy vs ChromaDB retrieval comparison
```

## Setup

Requirements: Python 3.10+, [Ollama](https://ollama.com).

```bash
# models
ollama pull hf.co/unsloth/Qwen3.5-2B-GGUF:UD-Q4_K_XL
ollama pull nomic-embed-text

# Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

Run the pipeline once, from the project root, in this order:

```bash
python src/prelucrare_pdf.py     # → json/pagini.json
python src/chunking.py           # → json/chunkuri.json
python src/embading.py           # → output/vectori.npy
python src/indexare_chroma.py    # → database/
```

Then ask questions:

```bash
python src/cautare.py
```

Type `exit` to quit. Each answer is printed with its sources (pages, section, similarity score) and timings.

## Design decisions

- **Structural chunking instead of fixed-size**: chunks never mix two sections, so each embedding represents a single topic.
- **Page numbers kept on every line**, so a chunk that spans two pages reports both.
- **Temperature 0** for reproducible answers; the system prompt is fixed and versioned, because small prompt changes change the answers.
- **English corpus**: Romanian text costs ~30% more tokens for the same content, which matters on a CPU.
- **Q4 over Q8**: Q8 was ~35% slower on this hardware for a small quality gain.
- **No fixed similarity threshold**: scores sit in a narrow band (~0.6–0.85), and a correct answer was retrieved with a score as low as 0.67.

## Known limitations

- Indentation of code examples is lost during PDF extraction, which can change the meaning of Python code.
- Only top-level sections (e.g. `4.1`) are detected as boundaries; sub-sections (e.g. `4.7.1`) are not in the PDF outline.
- The 2B model occasionally cites the wrong page or slightly distorts information from the context.
- Prompt reading on CPU is slow, so larger contexts (more or bigger chunks) directly increase answer time.

## Roadmap

- [x] **Phase 0** – local LLM setup, measurements (speed, tokens, quantization, embeddings)
- [x] **Phase 1** – end-to-end local RAG (extraction, chunking, embeddings, ChromaDB, generation, CLI)
- [ ] **Phase 3** – test set: ~50 questions with reference answers and source pages
- [ ] **Phase 2** – compare chunking strategies: chunk sizes, sentence-based chunking, neighbour expansion (small-to-big)
- [ ] **Phase 4** – automatic evaluation: hit rate@k, MRR, faithfulness and answer relevancy (RAGAS / LLM-as-a-judge), page-citation accuracy
- [ ] **Phase 5** – analysis: which strategy wins, and how reliable the local judge is compared to manual labels

## License

Code: MIT. Corpus: *Python Tutorial* © Python Software Foundation, used under the PSF documentation license.
