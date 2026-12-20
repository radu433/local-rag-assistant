import json
import sys
from pathlib import Path

import chromadb
import numpy as np

# Fișierul e în tests/, iar funcțiile sunt în src/.
# Adăugăm src/ la locurile în care Python caută module, ca să meargă importurile.
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import CHUNKURI, VECTORI, CHROMA_DB
from cautare import cauta, cauta_chroma

INTREBARI = [
    "What does range(5) generate?",
    "How do you create an empty set in Python?",
    "Why does -3**2 give -9 in Python?",
    "Why is the language called Python?",
    "When does the else clause of a for loop run?",
    "How do I connect to a PostgreSQL database in Python?",
]
K = 3


if __name__ == "__main__":
    # încărcăm datele o singură dată
    vectori = np.load(VECTORI)
    with open(CHUNKURI, "r", encoding="utf-8") as f:
        chunkuri = json.load(f)
    client = chromadb.PersistentClient(path=str(CHROMA_DB))
    collection = client.get_collection(name="tutorial_python")

    identice = 0
    dif_maxima = 0.0

    for q in INTREBARI:
        r_numpy = cauta(q, vectori, chunkuri, k=K)
        r_chroma = cauta_chroma(q, collection, k=K)

        ids_numpy = [c["id"] for s, c in r_numpy]
        ids_chroma = [c["id"] for s, c in r_chroma]

        # cea mai mare diferență de scor între cele două, pe aceeași poziție
        dif = max(abs(s1 - s2) for (s1, _), (s2, _) in zip(r_numpy, r_chroma))
        dif_maxima = max(dif_maxima, dif)

        acelasi_top = ids_numpy == ids_chroma
        if acelasi_top:
            identice += 1

        print(q)
        print("  numpy: ", [(c["id"], round(float(s), 4)) for s, c in r_numpy])
        print("  chroma:", [(c["id"], round(float(s), 4)) for s, c in r_chroma])
        print(f"  același top {K}: {'DA' if acelasi_top else 'NU'} | diferență maximă de scor: {dif:.6f}")
        print()

    print(f"Rezumat: {identice}/{len(INTREBARI)} întrebări cu același top {K}, "
          f"diferența maximă de scor: {dif_maxima:.6f}")