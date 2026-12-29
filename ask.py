# Answers a question using only the company documents.
# It finds the most relevant chunks, gives them to the language model with the
# question, and prints the answer and the sources it used.
#
# Usage: python3 ask.py "¿Cuántos días de vacaciones tengo?"
#        python3 ask.py --sources-only "límite del hotel"   (search without the model)

import sys

from rag import LLM_URL, open_db, post_json, search

# Chunks with a lower score are clearly unrelated, so they are not given to the model.
# It is kept low on purpose: with these documents, right answers scored as low as 0.27
# and unrelated questions as high as 0.38, so the model decides whether the chunks
# really answer the question.
MIN_SCORE = 0.20

SYSTEM = """Eres el asistente interno de una empresa. Responde en español y SOLO con la \
información de los fragmentos de documentos que se te dan. Cita el número del fragmento \
entre corchetes, por ejemplo [2]. Si los fragmentos no contienen la respuesta, di que no \
aparece en la documentación y no inventes nada. Sé breve y concreto."""


def main():
    args = sys.argv[1:]
    sources_only = "--sources-only" in args
    args = [a for a in args if a != "--sources-only"]
    if len(args) != 1:
        sys.exit('Usage: python3 ask.py [--sources-only] "your question"')
    question = args[0]

    db = open_db()
    found = [c for c in search(db, question) if c["score"] >= MIN_SCORE]
    if not found:
        print("No relevant information found in the documents.")
        return

    if not sources_only:
        context = "\n\n".join(
            f"[{n}] {c['title']} - {c['section']} (página {c['page']})\n{c['text']}"
            for n, c in enumerate(found, start=1)
        )
        answer = post_json(LLM_URL, {
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": f"Fragmentos:\n\n{context}\n\nPregunta: {question}"},
            ],
            "temperature": 0.2,       # low temperature: stick to the facts
        })
        print(answer["choices"][0]["message"]["content"].strip())
        print()

    print("Sources:")
    for n, c in enumerate(found, start=1):
        print(f"  [{n}] {c['title']} · {c['section']} · page {c['page']} · score {c['score']:.2f}")


if __name__ == "__main__":
    main()
