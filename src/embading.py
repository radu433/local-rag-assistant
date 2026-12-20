import numpy as np
import json
import ollama
import time
from config import CHUNKURI, VECTORI

def fa_embadding(texte,lot=16):
    vectori=[]
    for start in range(0,len(texte),16):
        lot=texte[start:start+16]
        rezultat=ollama.embed(model="nomic-embed-text",input=lot)
        vectori.extend(rezultat.embeddings)
        print(f"{len(vectori)}/{len(texte)}")
    return vectori

if __name__=="__main__":
    with open(CHUNKURI,"r",encoding="utf-8") as f:
        y=json.load(f)
    texte=["search_document: "+ c["text"] for c in y]
    start=time.time()
    vector=fa_embadding(texte)
    print("a durat:",time.time()-start)
    np.save(VECTORI,np.array(vector))
    print(np.array(vector).shape) 
    