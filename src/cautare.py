import numpy as np
import ollama
import json
from ollama import chat
import chromadb
from config import CHUNKURI, VECTORI,CHROMA_DB

MODEL = "hf.co/unsloth/Qwen3.5-2B-GGUF:UD-Q4_K_XL"
SYSTEM_PROMPT = """You are an assistant that answers questions about the Python Tutorial.
Answer ONLY using the information in the context below.
The context contains several excerpts; some may be irrelevant, ignore those.
If the answer is not in the context, say "I don't know based on the provided context."
Do not use outside knowledge. Answer concisely, in at most 4 sentences.
Mention the page number(s) you used."""


def cosinus(a,b):
    return np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b))

def construirea_promptului(intrebare,chunkuri_context):
     blocuri=[]
     for  c in chunkuri_context:            
        blocuri.append(f"Pagina start:{c['pagina_start']}, pagina end: {c['pagina_end']} sectiune : {c['sectiune']}\n text: {c['text']} ")
     context="\n\n".join(blocuri)
     continut_user=f"Context:\n{context}\n\nQuestion: {intrebare}"
             
     message=[
                     { "role": "system", "content":SYSTEM_PROMPT},
                     {"role":"user", "content":continut_user}
                 ]
     return message
 
def embed_intrebare(intrebare):
    vector_intrebare=ollama.embed(
            model="nomic-embed-text",
                input="search_query: " +intrebare
        ).embeddings[0]  
    return vector_intrebare


def cauta(intrebare, vectori, chunkuri, k=3):
    vector_intrebare=embed_intrebare(intrebare)
    scor=np.zeros(len(vectori))
    for i in range(len(vectori)):
        scor[i]=cosinus(vector_intrebare,vectori[i])
    indici=np.argsort(scor)[::-1][:k]    
    return [(scor[j], chunkuri[j]) for j in indici]


def cauta_in_vecini(rezultate,chunkuri,n_vecini=1):
    iduri=set()
    for s,c in rezultate:
        id_gasit = c["id"]
        iduri.add(id_gasit)
        for pas in range(1,n_vecini+1):
             for id_vecin in (id_gasit-pas,id_gasit+pas):
                  if not(0<=id_vecin<len(chunkuri)):
                       continue
                  vecin=chunkuri[id_gasit]
                  if(vecin["capitol"]==c["capitol"]and vecin["sectiune"]==c["sectiune"]):
                       iduri.add(id_vecin)
    return[chunkuri[i] for i in sorted(iduri)]
        

     
def cauta_chroma(intrebare,collection,k=3):
     vector_intrebare=embed_intrebare(intrebare)
     rezultat=collection.query(query_embeddings=[vector_intrebare],n_results=k)
     ids = rezultat["ids"][0]
     distante = rezultat["distances"][0]
     texte = rezultat["documents"][0]
     metadate = rezultat["metadatas"][0] 

     rezultate=[]
     for i in range(len(ids)):
          scor= 1-distante[i]
          chunk={
               "id":int(ids[i]),
               "text":str(texte[i]),
               "pagina_start": metadate[i]["pagina_start"],
               "pagina_end": metadate[i]["pagina_end"],
               "capitol": metadate[i]["capitol"] or None,
               "sectiune":metadate[i]["sectiune"] or None,

          }
          rezultate.append((scor,chunk))
     return rezultate
          

if __name__=="__main__":

        client = chromadb.PersistentClient(path=str(CHROMA_DB))
        collection = client.get_collection(name="tutorial_python")
    
        vectori=np.load(VECTORI)
    
    
        with open(CHUNKURI,"r",encoding="utf-8") as f:
                chunkuri=json.load(f)
    
        chat(model=MODEL, messages=[{"role": "user", "content": "Salut"}], think=False)
                
        while(True):
            intrebare = input("Întrebarea: ")
    
            if intrebare=="exit":
                 break
    
            rezultate=cauta(intrebare, vectori, chunkuri)  
            message=construirea_promptului(intrebare,[c for _, c in rezultate])
            response = chat(
            model=MODEL,
            messages=message,
            think=False,
            options={"temperature": 0, "num_ctx": 4096, "num_predict": 200},
        )
            print("\n=== Răspuns ===")
            print(response.message.content)
    
            print("\n=== Surse ===")
            for s, c in rezultate:
                print(f"  {s:.3f} | pag. {c['pagina_start']}-{c['pagina_end']} | {c['sectiune']}")
    
            print("\n=== Timpi ===")
            print("tokeni prompt:", response.prompt_eval_count)
            print("citire prompt (s):", round(response.prompt_eval_duration / 1e9, 1))
            print("generare (s):", round(response.eval_duration / 1e9, 1))

        


    
   