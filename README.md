# jetson-rag

A private document assistant that runs entirely on an NVIDIA Jetson Orin Nano. Ask a question in plain language and it answers using only your PDF documents, citing the document, section and page it used. Your documents and questions never leave the machine.

It uses a technique called RAG (retrieval-augmented generation): first find the parts of the documents that match the question, then give only those parts to a language model to write the answer.

## How it works

```
Preparing (ingest.py, once)
  PDF ─► text ─► chunks (one section each) ─► embedding model ─► index.db

Asking (ask.py, each question)
  question ─► embedding ─► 4 closest chunks ─► language model ─► answer + sources
```

An embedding is a list of numbers that represents the meaning of a text. Texts about the same thing get similar numbers even if they use different words, so "¿Puedo trabajar desde casa?" finds the section about *teletrabajo*.

## Project structure

```
.
├── make_samples.py  # Creates sample PDFs of a made-up company in docs/
├── rag.py           # Shared code: PDF reading, chunking, embeddings, search
├── ingest.py        # Indexes every PDF in docs/ into index.db
├── ask.py           # Answers a question from the indexed documents
├── docs/            # Your PDFs (ignored by Git)
└── index.db         # The index (ignored by Git)
```

## Requirements

Everything comes preinstalled on a Jetson with JetPack and Ubuntu 24.04, except llama.cpp:

- Python 3 with `numpy`
- `pdftotext` and `pdfinfo` (poppler-utils)
- LibreOffice, only for `make_samples.py`
- [llama.cpp](https://github.com/ggml-org/llama.cpp) built with CUDA, for `llama-server`

## Start the two model servers

Each one in its own terminal.

**Embedding model** (on the CPU, port 8081, about 300 MB):

```bash
llama-server -hf ggml-org/embeddinggemma-300M-GGUF --embeddings -ngl 0 -c 2048 \
  --host 127.0.0.1 --port 8081
```

**Language model** (on the GPU, port 8080):

```bash
llama-server -hf nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB --jinja --no-mmproj \
  -c 4096 -np 1 -b 512 -ub 128 --cache-ram 0 --host 127.0.0.1 --port 8080
```

The first run downloads each model. On an 8 GB Jetson both fit, but memory is very tight: close other programs first. Only the embedding model is needed to run `ingest.py` and `ask.py --sources-only`.

## Usage

1. Put your PDFs in `docs/`, or create the sample documents:

   ```bash
   python3 make_samples.py
   ```

2. Index them. Run it again whenever you add, change or remove a PDF; unchanged files are skipped:

   ```bash
   python3 ingest.py
   ```

3. Ask:

   ```bash
   python3 ask.py "¿Cuántos días de vacaciones tengo al año?"
   python3 ask.py --sources-only "límite del hotel"     # search only, no language model
   ```

Example answer:

```
Tienes derecho a 23 días laborables de vacaciones al año y deben solicitarse con
al menos 15 días naturales de antelación [1].

Sources:
  [1] Manual del empleado · 3. Vacaciones y permisos · page 1 · score 0.60
  ...
```

## Sample documents

`make_samples.py` creates five PDFs for **Vertiente Logística S.L., a company that does not exist**: an employee handbook, a travel expenses policy, an IT security policy, a customer support procedure with response times, and a price list. Every name, email address and figure in them is invented.

## Settings

| Setting | Where | Default |
| ------- | ----- | ------- |
| `EMBED_URL` | environment variable | `http://127.0.0.1:8081/v1/embeddings` |
| `LLM_URL` | environment variable | `http://127.0.0.1:8080/v1/chat/completions` |
| `CHUNK_CHARS` | `rag.py` | 900 characters per chunk at most |
| `MIN_SCORE` | `ask.py` | 0.20: chunks below it are not used |

`ingest.py` expects section headings such as `3. Vacaciones y permisos` to split documents by section. Documents without them are split by size only.

## Limits

- The score of a chunk does not reliably tell whether it answers the question, so `MIN_SCORE` only removes clearly unrelated chunks. The language model is told to say when the answer is not in the documents.
- Scanned PDFs (images without text) are not supported.
- The language model can still make mistakes: check important answers against the cited source.

## License

[MIT](LICENSE)
