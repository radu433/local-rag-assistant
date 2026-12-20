import chromadb
import os
import numpy as np
import json
from config import CHUNKURI, VECTORI, CHROMA_DB

if __name__ == "__main__":

    vectori=np.load(VECTORI)
    with open(CHUNKURI, "r", encoding="utf-8") as f:
        chunkuri = json.load(f)


    
    client=chromadb.PersistentClient(path=str(CHROMA_DB))

    collection=client.get_or_create_collection(
                                           name="tutorial_python",
                                           configuration={"hnsw": {"space": "cosine"}},
                                            )

    collection.upsert(
    ids=[str(c["id"]) for c in chunkuri],
    documents=[c["text"] for c in chunkuri],
    metadatas=[{"pagina_start": c["pagina_start"],
                "pagina_end": c["pagina_end"],
              "capitol": c["capitol"] or "",
              "sectiune": c["sectiune"] or ""} for c in chunkuri],
    embeddings=vectori.tolist(),
    )
    print(collection.count())