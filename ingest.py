# Prepares the documents: reads every PDF in docs/, splits it into chunks,
# computes the embedding of each chunk and saves everything in index.db.
# Run it again after adding, changing or removing documents: unchanged files
# are skipped.
#
# Usage: python3 ingest.py

import sys

from rag import DB_PATH, DOC_PREFIX, DOCS_DIR, embed, file_hash, open_db, pdf_pages, pdf_title, split_into_chunks


def main():
    files = sorted(DOCS_DIR.glob("*.pdf"))
    if not files:
        sys.exit(f"No PDF files in {DOCS_DIR}")
    db = open_db()

    # Forget documents whose file no longer exists
    names = {f.name for f in files}
    for (name,) in db.execute("SELECT file FROM documents").fetchall():
        if name not in names:
            db.execute("DELETE FROM documents WHERE file = ?", (name,))
            print(f"removed   {name}")

    for path in files:
        digest = file_hash(path)
        saved = db.execute("SELECT hash FROM documents WHERE file = ?", (path.name,)).fetchone()
        if saved and saved[0] == digest:
            print(f"unchanged {path.name}")
            continue

        title = pdf_title(path)
        chunks = split_into_chunks(pdf_pages(path))
        # The section name is added to each chunk, so a chunk about "4. Teletrabajo"
        # is found even if its text never says the word
        texts = [DOC_PREFIX.format(title=title) + f"{c['section']}\n{c['text']}" for c in chunks]
        vectors = embed(texts)

        # Replace the old version of the document, if there was one
        db.execute("DELETE FROM documents WHERE file = ?", (path.name,))
        document_id = db.execute("INSERT INTO documents (file, title, hash) VALUES (?, ?, ?)",
                                 (path.name, title, digest)).lastrowid
        db.executemany(
            "INSERT INTO chunks (document_id, page, section, text, embedding) VALUES (?, ?, ?, ?, ?)",
            [(document_id, c["page"], c["section"], c["text"], v.tobytes()) for c, v in zip(chunks, vectors)],
        )
        db.commit()
        print(f"indexed   {path.name}: {len(chunks)} chunks ({title})")

    total = db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    print(f"{total} chunks in {DB_PATH.name}")


if __name__ == "__main__":
    main()
