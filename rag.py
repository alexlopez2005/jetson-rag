# Shared code for the document assistant: reading PDFs, splitting them into
# chunks, turning text into embeddings and searching the database.
# It uses the Python standard library, numpy, and the pdftotext/pdfinfo programs.

import hashlib
import json
import os
import re
import sqlite3
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np

HERE = Path(__file__).parent
DOCS_DIR = HERE / "docs"              # put your PDFs here
DB_PATH = HERE / "index.db"           # the database that ingest.py creates

# The two model servers (both run with llama-server)
EMBED_URL = os.environ.get("EMBED_URL", "http://127.0.0.1:8081/v1/embeddings")
LLM_URL = os.environ.get("LLM_URL", "http://127.0.0.1:8080/v1/chat/completions")

# A chunk grows paragraph by paragraph until it reaches about this many characters
CHUNK_CHARS = 900

# EmbeddingGemma works best when questions and documents get these prefixes
QUERY_PREFIX = "task: search result | query: "
DOC_PREFIX = "title: {title} | text: "

# A section heading in the documents looks like "3. Vacaciones y permisos"
HEADING = re.compile(r"^\d{1,2}\.\s+\S")


# Sends a POST request with a JSON body and returns the JSON answer
def post_json(url, payload, timeout=300):
    request = Request(url, data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=timeout) as response:
        return json.load(response)


# Turns a list of texts into embeddings: one row of numbers per text.
# Each row is scaled to length 1, so comparing two rows is a simple dot product.
def embed(texts, batch=16):
    rows = []
    for start in range(0, len(texts), batch):
        answer = post_json(EMBED_URL, {"input": texts[start:start + batch]})
        rows += [item["embedding"] for item in sorted(answer["data"], key=lambda d: d["index"])]
    vectors = np.array(rows, dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


# Fingerprint of a file, to know whether it changed since the last ingest
def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Reads the title from the PDF properties, or uses the file name
def pdf_title(path):
    info = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True).stdout
    match = re.search(r"^Title:\s*(.+)$", info, re.MULTILINE)
    return match.group(1).strip() if match else path.stem.replace("-", " ").capitalize()


# Returns the text of each page. -layout keeps table columns apart.
def pdf_pages(path):
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"],
                          capture_output=True, text=True, check=True).stdout
    return text.split("\f")           # pdftotext separates pages with a form feed


# Splits a document into chunks that each stay inside one section.
# Each chunk remembers its page and section, so answers can cite them.
def split_into_chunks(pages):
    chunks, section, current, current_page = [], "", [], 1

    def close():
        text = "\n".join(current).strip()
        if text:
            chunks.append({"page": current_page, "section": section, "text": text})
        current.clear()

    for page_number, page in enumerate(pages, start=1):
        # Paragraphs are separated by blank lines
        for paragraph in re.split(r"\n\s*\n", page):
            # Turn table columns ("Hotel      110 €") into "Hotel | 110 €"
            lines = [re.sub(r"\s{2,}", " | ", line.strip()) for line in paragraph.splitlines()]
            lines = [line for line in lines if line]
            # A heading is a short first line such as "3. Vacaciones y permisos".
            # The text right below it can be in the same paragraph, so only the
            # first line is taken as the section name.
            if lines and HEADING.match(lines[0]) and len(lines[0]) <= 80:
                close()                           # a new section starts a new chunk
                section = lines.pop(0)
                current_page = page_number
            paragraph = " ".join(lines)
            if not paragraph:
                continue
            size = sum(len(p) for p in current) + len(paragraph)
            if current and size > CHUNK_CHARS:    # the chunk is full
                close()
            if not current:
                current_page = page_number
            current.append(paragraph)
    close()
    return chunks


# Opens the database and creates its tables the first time
def open_db():
    db = sqlite3.connect(DB_PATH)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY,
            file TEXT UNIQUE NOT NULL,
            title TEXT NOT NULL,
            hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY,
            document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            page INTEGER NOT NULL,
            section TEXT NOT NULL,
            text TEXT NOT NULL,
            embedding BLOB NOT NULL
        );
    """)
    return db


# Finds the chunks whose meaning is closest to the question.
# Returns a list of dictionaries, best match first, each with its score from -1 to 1.
def search(db, question, top_k=4):
    rows = db.execute("""
        SELECT chunks.text, chunks.section, chunks.page, chunks.embedding,
               documents.title, documents.file
        FROM chunks JOIN documents ON documents.id = chunks.document_id
    """).fetchall()
    if not rows:
        return []
    matrix = np.stack([np.frombuffer(row[3], dtype=np.float32) for row in rows])
    query = embed([QUERY_PREFIX + question])[0]
    scores = matrix @ query               # cosine similarity, because all rows have length 1
    best = np.argsort(-scores)[:top_k]
    return [{"text": rows[i][0], "section": rows[i][1], "page": rows[i][2],
             "title": rows[i][4], "file": rows[i][5], "score": float(scores[i])} for i in best]
