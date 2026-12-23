from cautare import cauta
import re
import json
import numpy as np
from config import INTREBARI,CHUNKURI,VECTORI,EVALUARE


def normalizare(text):
    return re.sub(r"\s+"," ",text)

def propozitie_relevanta(rezultat,dovezi):
    for r,rez in enumerate(rezultat):
        for d in dovezi:
            if normalizare(d) in normalizare(rez[1]["text"]):
                return r+1

    return None

def calculeaza_metrici(rezultate):
   n=len(rezultate)
   suma,c1,c3,c5=0,0,0,0
   if n==0:
       return{"n":n,"hit@1":0,"hit@3":0,"hit@5":0,"MRR":0}
   for r in rezultate:
       if r["pozitie"] is not None:
            e=r["pozitie"]
            if e<=1:
                c1+=1
            if e<=3:
                c3+=1
            if e<=5:
                c5+=1
            suma+=1/e

   return {"n": n,
        "hit@1": c1 / n,
        "hit@3": c3 / n,
        "hit@5": c5 / n,
        "MRR": suma / n
        }
   
def evalueaza(intrebari,vectori,chunkuri,k=5):
    lista=[]
    for i in intrebari:
        rezultat=cauta(i["intrebare"],vectori,chunkuri,k)
        if i["dovezi"]:
            rezultat_poitie=propozitie_relevanta(rezultat,i["dovezi"])
            
        else:
          rezultat_poitie=None

        lista.append({"id":i["id"],"dificultate":i["dificultate"],"pozitie":rezultat_poitie,"scor_top1":float(rezultat[0][0])})
        print(f"lista:{lista}, | intrebarea: {i["intrebare"]}")
        
    
    return lista    

def rezumat(rezultate):  
    toate_metricile = {}

    print(f"{'':<8} {'n':>4} {'hit@1':>7} {'hit@3':>7} {'hit@5':>7} {'MRR':>7}")

    for d in ["usor","mediu","greu"]:
       grup=[r for r in rezultate if r["dificultate"] == d ]
       metrici=calculeaza_metrici(grup)
       toate_metricile[d] = metrici
       print(f"{d:<8} {metrici['n']:>4} {metrici['hit@1']:>7.0%} {metrici['hit@3']:>7.0%} {metrici['hit@5']:>7.0%} {metrici['MRR']:>7.2f}")

    normale = [r for r in rezultate if r["dificultate"] != "fara_raspuns"]
    metrici = calculeaza_metrici(normale)
    toate_metricile["total"] = metrici
    print(f"{'TOTAL':<8} {metrici['n']:>4} {metrici['hit@1']:>7.0%} {metrici['hit@3']:>7.0%} "
          f"{metrici['hit@5']:>7.0%} {metrici['MRR']:>7.2f}")

    capcane = [r for r in rezultate if r["dificultate"] == "fara_raspuns"]
    medie_normale = sum(r["scor_top1"] for r in normale) / len(normale) if normale else 0
    medie_capcane = sum(r["scor_top1"] for r in capcane) / len(capcane) if capcane else 0
    toate_metricile["capcane"] = {
        "n": len(capcane),
        "scor_top1_mediu_capcane": medie_capcane,
        "scor_top1_mediu_normale": medie_normale,
    }

    print()
    print(f"Scor mediu top 1, întrebări normale: {medie_normale:.3f}")
    print(f"Scor mediu top 1, capcane:           {medie_capcane:.3f}")

    return toate_metricile



if __name__ == "__main__":

    with open(CHUNKURI,"r",encoding="utf-8") as f:
        chunkuri=json.load(f)

    with open(INTREBARI,"r",encoding="utf-8") as g:
        intrebari=json.load(g)

    vectori=np.load(VECTORI)


    rezultate = evalueaza(intrebari, vectori, chunkuri)
    
    print()

    metrici = rezumat(rezultate)

    with open(EVALUARE / "evaluare_retrieval_chunkuri_max_2000.json", "w", encoding="utf-8") as f:
        json.dump({"rezultate": rezultate, "metrici": metrici}, f, ensure_ascii=False, indent=2)
    print("\nSalvat în", EVALUARE / "evaluare_retrieval.json")
            
