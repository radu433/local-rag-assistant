import json
import pymupdf
from config import PDF, PAGINI, CHUNKURI,MAX_CARACTERE

    
def inchide_chunk(randuri_etichetate,id):
    if(len(randuri_etichetate)==0):
        return None
    text="\n".join(r["text"] for r in randuri_etichetate)
    pagina_start=randuri_etichetate[0]["pagina"]
    pagina_end=randuri_etichetate[-1]["pagina"]
    capitol=randuri_etichetate[0]["capitol"]
    sectiune=randuri_etichetate[-1]["sectiune"]
    
    return {"id": id, "text": text, "pagina_start": pagina_start,
            "pagina_end": pagina_end, "capitol": capitol, "sectiune": sectiune}

def fa_chunk(randuri_etichetate,max_caratere=MAX_CARACTERE,overlaps=2,min_caractere=200):
   chunkuri=[] #r["sectiune"]!=curente[-1]["sectiune"]
   curente=[]
   lungime=0
   for r in randuri_etichetate:
        if(len(curente)!=0 and ((r["capitol"]!=curente[-1]["capitol"]) or (r["sectiune"]!=curente[-1]["sectiune"] and lungime>=min_caractere) )):
             chunkuri.append(inchide_chunk(curente,len(chunkuri)))
             curente=[]
             lungime=0
        elif lungime+len(r["text"])+1>max_caratere:
            chunkuri.append(inchide_chunk(curente,len(chunkuri)))
            curente=curente[-overlaps:] if overlaps>0 else[]
            lungime=0
            for x in curente:
                lungime+=len(x["text"])+1
        curente.append(r)
        lungime+=len(r["text"])+1
   if curente:     
    chunkuri.append(inchide_chunk(curente,len(chunkuri)))
   return chunkuri

def etichetare(y,titluri):
    raduri_etichetate=[]
    sectiune_curenta=None
    capitol_anterior=None 

    for obiect in y:
        if(obiect["capitol"]!= capitol_anterior):
            sectiune_curenta=None
            capitol_anterior=obiect["capitol"]     
        for rand in obiect["text"].split("\n"):
            parti = rand.strip().split(" ", 1)
            if(len(parti)==2 and parti[0].replace(".", "").isdigit() and parti[1] in titluri):
                        sectiune_curenta=parti[1]
            raduri_etichetate.append({"text":rand,"pagina":obiect["pagina"],"capitol":obiect["capitol"],"sectiune":sectiune_curenta})    
    return raduri_etichetate

if __name__ == "__main__":
    doc = pymupdf.open(PDF)
    tabel = doc.get_toc()
    doc.close()
    titluri = {titlu for nivel, titlu, pag in tabel if nivel >= 2}

    with open(PAGINI, "r", encoding="utf-8") as f:
        y = json.load(f)

    randuri_etichetate = etichetare(y, titluri)
    chunkuri = fa_chunk(randuri_etichetate)
    with open(CHUNKURI, "w", encoding="utf-8") as g:
        json.dump(chunkuri, g, ensure_ascii=False, indent=2)

    lungimi = [len(c["text"]) for c in chunkuri]
    print("chunk-uri:", len(chunkuri))
    print("min:", min(lungimi), "medie:", sum(lungimi) // len(lungimi), "max:", max(lungimi))