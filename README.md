# Local Privacy-First RAG Assistant

A Retrieval-Augmented Generation (RAG) assistant that runs 100% locally on a laptop CPU. It uses no cloud APIs, and no data ever leaves the machine. It answers questions about a PDF document with a small quantized LLM and cites the pages it used.

The project also measures how well the system works. It compares chunk sizes and context sizes, scores answers automatically (refusals, page citations, an LLM judge), checks the judge against reference labels, and validates the final configuration on held-out questions.

The final configuration uses structural chunks of up to 1000 characters, top-3 retrieval, Qwen3.5-2B (Q4), on a CPU-only laptop.

| Headline result (final config) | Tuning set (44 q) | Held-out set (15 q) |
|---|---|---|
| Retrieval hit@3 | 94% (34/36) | 75% (9/12) |
| Answers judged correct | 94% (34/36) | 83% (10/12) |
| Correct refusal on out-of-scope questions | 100% (8/8) | 100% (3/3) |
| Average time per answer | 22 s | 21 s |

## How it works

```
PDF ──► clean pages ──► structural chunks ──► embeddings ──► vector store
                                                                  │
question ──► embedding ──► top-k similar chunks ──► prompt ──► local LLM ──► answer + cited pages
```

1. Extraction and cleaning: text is extracted page by page. Running headers, page footers, "continued on next page" markers and typographic ligatures (`ﬁ` → `fi`) are removed. Footnotes are kept, because they contain real content.
2. Labeling: every line is tagged with its page, chapter and section, using the PDF's table of contents and by detecting section-heading lines in the text.
3. Structural chunking: lines are grouped into chunks of up to `MAX_CARACTERE` characters (1000 in the final configuration). A chunk always closes at a chapter boundary. It also closes at a section boundary, unless it is still very small (for example a lone chapter title), in which case it continues into the first section. Chunks split by size keep a 2-line overlap.
4. Embeddings: each chunk is embedded with `nomic-embed-text`, using the model's task prefixes (`search_document:` / `search_query:`).
5. Retrieval: the 3 chunks with the highest cosine similarity to the question are kept (top-k = 3). This is implemented twice: by hand with NumPy and with ChromaDB, and the two give identical results.
6. Generation: the retrieved chunks, each labeled with its pages, are passed as context to the local LLM. The instructions tell it to answer only from the context, to cite the pages it used, and to say *"I don't know based on the provided context"* when the answer is not there.

## Tech stack

| Component | Choice |
|---|---|
| Generator LLM | Qwen3.5-2B, Q4 quantization (GGUF), served by **Ollama**, temperature 0 |
| Judge LLM | `qwen3:4b` (thinking off, JSON-schema output) |
| Embeddings | `nomic-embed-text` (768 dimensions) |
| PDF parsing | PyMuPDF |
| Vector store | ChromaDB (persistent, cosine) plus a hand-written NumPy version |
| Corpus | *Python Tutorial, Release 3.7* (Python Software Foundation), 114 content pages |

Hardware: Intel i7-8650U (4 cores, laptop CPU), 16 GB DDR4-2400, no dedicated GPU. Everything runs on the CPU, inside WSL2.

## Evaluation

### Test sets

| Set | Questions | Purpose |
|---|---|---|
| Tuning set (`json/set_test.json`) | 44: 12 easy (facts), 12 medium (explanations), 12 hard (paraphrased, no keywords from the text), 8 out-of-scope traps | used to choose all parameters |
| Held-out set (`json/set_validare.json`) | 15: 4 easy, 4 medium, 4 hard, 3 traps | run **once**, on the final configuration, after all decisions were made |

Each answerable question has a reference answer, reference pages and one or more evidence phrases copied verbatim from the document. A retrieved chunk counts as relevant if it contains an evidence phrase after whitespace normalization. This definition is independent of how the document is chunked, so different chunkings can be compared fairly. All evidence phrases were verified automatically against the cleaned pages.

The traps ask about things the tutorial does not cover (PostgreSQL, Tkinter, the walrus operator, asyncio, dataclasses, Homebrew, `match`, PyTorch; plus pytest, Docker and Django in the held-out set). The pytest trap is deliberately hard: the tutorial does mention `unittest` and `doctest`, so related chunks are retrieved.

### 1. Chunk size (retrieval)

Retrieval was measured on the 36 answerable questions of the tuning set, using hit@k (is a relevant chunk in the top k?) and MRR.

| Max chunk size (chars) | 500 | **1000** | 1500 | 2000 | 2800 |
|---|---|---|---|---|---|
| hit@1 | 64% | **75%** | 56% | 67% | 64% |
| hit@3 | 89% | **94%** | 89% | 83% | 83% |
| hit@5 | 92% | **97%** | 94% | 92% | 92% |
| MRR | 0.76 | **0.84** | 0.71 | 0.77 | 0.75 |

1000 characters scores best on every metric, but the question groups behave differently:

| hit@3 by group | 500 | 1000 | 2000 |
|---|---|---|---|
| easy | 100% | 92% | 75% |
| medium | 100% | 100% | 100% |
| hard (paraphrased) | **67%** | 92% | 75% |

- Small chunks help factual questions. A short answer (an acronym, an operator) is not diluted inside a long chunk, so the chunk's embedding is "about" that fact.
- Small chunks hurt paraphrased questions. A 500-character chunk contains the evidence sentence, but not the surrounding words that connect it to a question phrased differently.
- Large chunks dilute the embedding. Between 2000 and 2800 the results barely change, because the chunker also closes chunks at section boundaries and most sections are shorter than 2000 characters anyway.
- hit@1 is noisy. For example, 1500 scores worse than both 1000 and 2000. The top two scores are often almost equal (0.6753 vs 0.6752 in one case), so small differences in where the text is cut can swap them. hit@3 is the relevant metric here, because the model receives the top 3, and it is also the most stable one.

The system uses no similarity threshold. The mean top-1 score is only slightly higher for answerable questions (0.747) than for traps (0.658), and the two distributions overlap: some traps score above 0.70, while one answerable question scored 0.52. A fixed threshold cannot separate them, so the out-of-scope decision is left to the LLM.

### 2. Context size: top-k vs neighbour expansion

Coverage is the share of evidence phrases that reach the model in its context. It was measured on 1000-character chunks.

| Context | Coverage | Avg. context size (chars) |
|---|---|---|
| top-3 | 93% | 2,721 |
| top-3 + neighbours (the chunk before and after each result, same section) | 93% | 6,501 (×2.4) |
| top-9 | **100%** | 7,966 |

Neighbour expansion added no evidence at all, at 2.4× the cost. The misses come from ranking: the right chunk is elsewhere in the document, ranked 4th to 9th. No evidence was lost by being cut at a chunk boundary. Structural chunking already keeps related text together, so a chunk's neighbours are usually the continuation of the same idea.

### 3. Answers: top-3 vs top-5 vs top-9

All 44 tuning questions were answered with each context size, and the answers were scored automatically.

| | **top-3** | top-5 | top-9 |
|---|---|---|---|
| Correct refusal on traps | 100% (8/8) | 100% (8/8) | 100% (8/8) |
| Wrong refusal on answerable questions | 3% (1/36) | 3% (1/36) | 0% |
| Answers judged **correct** by the LLM judge | 94% (34/36) | 92% (33/36) | 97% (35/36) |
| Answers that cite a page | **83%** | 78% | 69% |
| Correct page citation (exact page) | **90%** | 82% | 84% |
| Correct page citation (page within the right chunk) | **93%** | 89% | 88% |
| Cited pages present in the context (no invented pages) | **100%** | 96% | 96% |
| Avg. prompt tokens | **882** | 1,384 | 2,358 |
| Avg. time per answer | **22 s** | 24 s | 34 s |
| Truncated answers | 0 | 0 | 0 |

- Correctness is essentially equal. The differences are 1 to 2 questions out of 36, within noise. The only difference with a clear cause is the `len()` question: its chunk ranks 6th to 9th, so only top-9 retrieves it. With top-3 and top-5 the model refuses.
- More context means fewer and worse citations. With 9 chunks to choose from, the model cites less often and picks the wrong page more often.
- Refusals stay perfect even with 9 chunks. The 2B model did not start inventing answers to out-of-scope questions when given more text.
- top-3 is the final choice. Its answers are about as correct as the others, it cites best, and it costs 2.7× fewer tokens than top-9.

### 4. How reliable is the judge?

Correctness was graded by `qwen3:4b` against the reference answer (`correct` / `partial` / `incorrect`). Two prompt-design choices mattered:

- The reason comes before the verdict. The JSON schema puts `motiv` (the reason) before `verdict`. With the verdict first, the judge graded a deliberately reversed explanation as `partial`, even though its own reason said it was wrong. With the reason first, it graded the same answer `incorrect`.
- The prompt has an explicit contradiction rule: an answer that states the opposite of the reference on the main point is `incorrect`.

The judge was then checked in two ways:

| Check | Result |
|---|---|
| Agreement with reference labels on 24 random real answers (8 per configuration, 8 per difficulty) | **83%** (20/24), exact and binary |
| Deliberately wrong answers caught (10 answers on questions not used to tune the judge: reversed facts, subtle single-sentence errors, answering a different question, a plausible but non-recommended solution, a refusal) | **100%** (10/10), including all 4 subtle errors |

The 4 disagreements went both ways. In 2 cases the judge was more lenient: it accepted an answer that mixes the `while` condition into the `for` loop explanation. In 2 cases it was too strict: it misread long or list-formatted answers and claimed something was missing that was actually there. Because the errors roughly cancel, the aggregate percentages are not systematically inflated. The judge's written reasons are less reliable than its verdicts.

The reference labels for this check were drafted with a larger LLM; manual review is pending.

### 5. Held-out validation

All parameters (chunk size, k, prompts) were chosen on the tuning set, so its numbers are optimistic. The final configuration was then run once on 15 new questions, with no changes afterwards.

| Metric (top-3) | Tuning set (44 q) | Held-out set (15 q) |
|---|---|---|
| hit@1 | 75% | 75% |
| hit@3 | 94% (34/36) | **75% (9/12)** |
| hit@5 | 97% | 83% |
| MRR | 0.84 | 0.77 |
| Answers judged correct | 94% (34/36) | 83% (10/12) |
| Correct refusal on traps | 100% (8/8) | 100% (3/3), including the pytest trap |
| Wrong refusal on answerable questions | 3% (1/36) | 8% (1/12) |
| Correct page citation (exact page) | 90% | 67% (6/9) |
| Avg. time per answer | 22.4 s | 21.2 s |

Retrieval generalizes less well than generation. hit@3 dropped from 94% to 75% (95% CI about 47% to 91% on 12 questions). The drop is likely a mix of mild overfitting of the chunk size to the tuning set and the small size of the held-out set. hit@1, refusals and timing stayed stable.

Two held-out answers were judged correct although the relevant passage was not retrieved, and both cited a page that does not contain the answer. This suggests the model may have answered from its own knowledge, which the prompt forbids, so a correct answer is not necessarily faithful to the context.

## Examples

| Case | What happened |
|---|---|
| Out-of-scope trap (PyTorch, Docker, pytest) | *"The provided context does not contain information about … I don't know based on the provided context."* |
| Missing retrieval (`len()`, top-3) | The right chunk is ranked 6th to 9th. The model refuses instead of guessing. |
| Subtle distortion (`for … else`) | The answer adds *"or when the condition becomes false"*, which is the `while` loop's behaviour, taken from the same paragraph. |
| Wrong page citation | The answer about `//` cites page 117 (the glossary) instead of page 10, although page 10 was in the context. |
| Incomplete reference answer | "How to modify a list while iterating?": the top-9 answer suggested building a new list. The judge flagged it, but the tutorial recommends this too (section 5.6), so the reference answer was extended and all configurations were re-judged. |
| Leaked metadata | A chunk without a section label was shown to the model as `section: None`, and one answer cited *"the section None"*. |

## Design decisions

- Chunking is structural instead of fixed-size. Chunks never mix two chapters, and they mix sections only to absorb a tiny title chunk, so each embedding represents a single topic.
- Chunk size (1000 chars) was chosen by measurement. It is also cheaper: half the prompt tokens of 2000-char chunks.
- top-3 won over larger contexts. It is about as correct, cites better, and is faster on a CPU, where reading the prompt dominates the answer time.
- Relevance labels are evidence phrases instead of chunk IDs, so that different chunkings can be compared fairly.
- Generation is separate from scoring. Answers are generated once (about 1.5 h for 3 × 44 questions, resumable after interruption) and scored as often as needed.
- Page numbers are kept on every line and shown to the model, so that it can cite them and citations can be checked automatically.
- Temperature is 0 for reproducible answers. The prompts are fixed and versioned.
- The corpus is in English. Romanian text costs about 30% more tokens for the same content, which matters on a CPU.
- The generator uses Q4 quantization. Q8 was about 35% slower on this hardware, for a small quality gain.

## Known limitations

- The test sets are small. With 12 questions per group, one question is about 8 percentage points, so differences between groups are often within noise.
- Parameters were tuned on the 44-question set. The held-out set shows lower retrieval (hit@3 75% vs 94%).
- The judge is small and from the same family: a 4B Qwen grades a 2B Qwen. Agreement with the reference labels is 83%, and its written reasons are sometimes wrong even when the verdict is right.
- Faithfulness is not measured. Correct answers may come from the model's prior knowledge instead of the retrieved context.
- Everything was measured on one document in one domain. The results may not transfer to other corpora.
- PDF extraction loses the indentation of code examples, which can change the meaning of Python code.
- Only top-level sections (for example `4.1`) are used as chunk boundaries.
- Speed is limited by the CPU: about 45 to 60 prompt tokens/s and about 10 generated tokens/s, so roughly 20 to 35 s per answer.

## Next steps

- Hybrid retrieval (BM25 + embeddings), for questions where an exact keyword matters (`len()`, operators, acronyms).
- A reranker over the top-9, to keep top-3's cost and citation quality with top-9's coverage. It would have recovered both retrieval misses discussed above.
- A faithfulness check: a judge that verifies every claim in the answer against the context.
- A larger local judge (for example a MoE model run with expert offloading), and a larger, manually labeled calibration set.

## Project structure

```
proiect_rag/
├── input/                    # source PDF
├── json/
│   ├── pagini.json           # cleaned, labeled pages
│   ├── chunkuri_{N}.json     # chunks for max size N
│   ├── set_test.json         # 44-question tuning set
│   ├── set_validare.json     # 15-question held-out set
│   ├── calibrare.json        # 24 answers with reference labels (judge calibration)
│   └── stricate.json         # 10 deliberately wrong answers (judge sanity check)
├── output/                   # large, regenerable files: embeddings, working outputs
├── results/                  # all evaluation results (JSON), versioned in git
├── database/                 # ChromaDB persistent storage
├── src/
│   ├── config.py             # all paths and MAX_CARACTERE, in one place
│   ├── prelucrare_pdf.py     # PDF → cleaned, labeled pages
│   ├── chunking.py           # pages → structural chunks
│   ├── embading.py           # chunks → embeddings (batched)
│   ├── indexare_chroma.py    # embeddings → ChromaDB collection
│   ├── cautare.py            # retrieval, prompt building, interactive CLI
│   ├── evaluare_retrival.py  # hit@k, MRR, context coverage (top-k vs neighbours)
│   ├── generare_raspunsuri.py# answers for top-3/5/9 (resumable)
│   ├── notare.py             # refusals, page-citation accuracy, timing
│   ├── judge.py              # LLM judge for correctness (resumable)
│   ├── calibrare.py          # judge vs reference labels + injected errors
│   └── validare.py           # one-shot run of the final config on the held-out set
└── tests/
    └── comparatie_cautari.py # NumPy vs ChromaDB retrieval comparison
```

## Setup

Requirements: Python 3.10+ and [Ollama](https://ollama.com).

```bash
# models
ollama pull hf.co/unsloth/Qwen3.5-2B-GGUF:UD-Q4_K_XL
ollama pull nomic-embed-text
ollama pull qwen3:4b          # only needed for the judge

# Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

Set `MAX_CARACTERE` in `src/config.py` (1000 for the final configuration), then build the index from the `src/` folder:

```bash
python prelucrare_pdf.py      # → json/pagini.json
python chunking.py            # → json/chunkuri_{N}.json
python embading.py            # → output/vectori_{N}.npy
python indexare_chroma.py     # → database/
```

Ask questions:

```bash
python cautare.py             # type "exit" to quit
```

Each answer is printed with its sources (pages, section, similarity score) and timings.

Reproduce the evaluation:

```bash
python evaluare_retrival.py   # retrieval metrics and context coverage
python generare_raspunsuri.py # answers for top-3/5/9 (≈1.5 h on CPU, resumable)
python notare.py              # refusals, citations, timing
python judge.py test          # judge sanity check on 5 known cases
python judge.py               # correctness judgments (≈40 min, resumable)
python calibrare.py           # judge reliability
python validare.py            # held-out set, final configuration
```

## Roadmap

- [x] Phase 0: local LLM setup and measurements (speed, tokens, quantization, embeddings)
- [x] Phase 1: end-to-end local RAG (extraction, chunking, embeddings, ChromaDB, generation, CLI)
- [x] Phase 2: chunk-size study (500 to 2800) and context study (top-k vs neighbour expansion)
- [x] Phase 3: test set of 44 questions with reference answers, pages and evidence phrases
- [x] Phase 4: automatic evaluation (hit@k, MRR, coverage, refusals, page citations, LLM judge, judge calibration)
- [x] Phase 5: analysis and held-out validation
- [ ] Next: hybrid retrieval, reranking, faithfulness, a larger judge

## License

Code: MIT. Corpus: *Python Tutorial* © Python Software Foundation, used under the PSF documentation license.
