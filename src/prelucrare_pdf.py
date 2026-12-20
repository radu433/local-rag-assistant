import unicodedata
import pymupdf
import json
from config import PDF, PAGINI

ANTET = "Python Tutorial, Release 3.7.0"
MARCAJE = {"(continued from previous page)", "(continues on next page)"}
#range pagini 1-125 ->6-130
#range pagini 0-5 -> -5-0
#pagini din toc index+1``
def curata_pagina(text):
        text=unicodedata.normalize("NFKC",text)
        randuri=text.strip().split("\n")
        randuri = [r for r in randuri if r.strip() not in MARCAJE]
        
        if len(randuri) > 0 and randuri[0] == ANTET:
            randuri.pop(0)

        subsol_strat=len(randuri)
        for i in range(len(randuri) - 1, max(len(randuri) - 4, -1), -1):
            rand=randuri[i].strip()
            if(rand.isdigit() or rand.startswith("Chapter ")) or (rand.replace(".","").isdigit() and rand.endswith(".")):
                subsol_strat=i
        
        randuri=randuri[:subsol_strat]

        return "\n".join(randuri)

pagini=[]
if __name__ == "__main__":
    doc = pymupdf.open(PDF)
    tabel = doc.get_toc()
    pagini = []
     
    for index in range(6,131):
        pag_toc=index+1
        capitol,sectiune=None,None
        pag_capitol,pag_sectiune=-1,-1

        for intrare in tabel:  
            nivel=intrare[0]
            titlu=intrare[1]
            pag=intrare[2]
            if pag<=pag_toc:
                if nivel==1:
                    capitol=titlu
                    pag_capitol=pag
                if nivel==2:
                    sectiune=titlu
                    pag_sectiune=pag
        if pag_sectiune<pag_capitol:
                sectiune=None
        text_curat=curata_pagina(doc[index].get_text())
        if text_curat:
            data={"pagina":index-5,"capitol":capitol,"sectiune":sectiune,"text":text_curat}                  
            pagini.append(data)
    with open(PAGINI,"w",encoding="utf-8") as f:
        json.dump(pagini,f,ensure_ascii=False,indent=2)

    print("Pagini salvate:" ,len(pagini))
    doc.close()



