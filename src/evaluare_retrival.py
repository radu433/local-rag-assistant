from cautare import cauta,cauta_in_vecini
import re
import json
import numpy as np
from config import INTREBARI,CHUNKURI,VECTORI,EVALUARE

COLOANE = ["acop_top3", "acop_vecini", "acop_top9", "car_top3", "car_vecini", "car_top9"]


def tabel_acoperire(rezultate):
    normale = [r for r in rezultate if r["dificultate"] != "fara_raspuns"]
    capcane = [r for r in rezultate if r["dificultate"] == "fara_raspuns"]

    grupuri = {d: [r for r in normale if r["dificultate"] == d]
               for d in ["usor", "mediu", "greu"]}
    grupuri["TOTAL"] = normale

    
    print()
    print(f"{'':<8}" + "".join(f"{c.replace('_', ' '):>13}" for c in COLOANE))

    medii_toate = {}
    for nume, grup in grupuri.items():
        medii = {col: medie([r[col] for r in grup]) for col in COLOANE}
        medii_toate[nume] = medii

        celule = []
        for col in COLOANE:
            v = medii[col]
            if v is None:
                celule.append(f"{'-':>13}")
            elif col.startswith("acop"):
                celule.append(f"{v:>13.0%}")
            else:
                celule.append(f"{v:>13.0f}")
        print(f"{nume:<8}" + "".join(celule))

    
    medii_capcane = {col: medie([r[col] for r in capcane])
                     for col in COLOANE if col.startswith("car")}
    medii_toate["capcane"] = medii_capcane
    print(f"\nCaractere medii în context la capcane: "
          f"top3 {medii_capcane['car_top3']:.0f}, "
          f"vecini {medii_capcane['car_vecini']:.0f}, "
          f"top9 {medii_capcane['car_top9']:.0f}")

    return medii_toate

def medie(valori):
    m=0
    k=0
    for i in valori:
        if i is not None:
            m+=i
        else:
            k+=1
    if len(valori)-k==0:
        return None
    else:
        return m/(len(valori)-k)


def normalizare(text):
    return re.sub(r"\s+"," ",text)

def acoperire(chunkuri_context,dovezi):
    if not dovezi:
        return None
    k=0
    text=" ".join(normalizare(c["text"])for c in chunkuri_context)
    for d in dovezi:
        if normalizare(d) in text:
            k+=1
    return k/len(dovezi)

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
   
def evalueaza(intrebari,vectori,chunkuri,k=9):
    lista=[]
    for i in intrebari:
        rezultat=cauta(i["intrebare"],vectori,chunkuri,k)
        
        if i["dovezi"]:
            pozitie = propozitie_relevanta(rezultat[:5], i["dovezi"])
        else:
            pozitie = None
        
        contexte = {
            "top3":   [c for _, c in rezultat[:3]],
            "vecini": cauta_in_vecini(rezultat[:3], chunkuri),
            "top9":   [c for _, c in rezultat],
        }

        evaluare = {
            "id": i["id"],
            "dificultate": i["dificultate"],
            "pozitie": pozitie,
            "scor_top1": float(rezultat[0][0]),
        }  

        for nume, context in contexte.items():
            evaluare[f"acop_{nume}"] = acoperire(context, i["dovezi"])
            evaluare[f"car_{nume}"] = sum(len(c["text"]) for c in context)

        lista.append(evaluare)
        print(f"{i['id']}: poz={pozitie}, "
              f"acop top3={evaluare['acop_top3']}, "
              f"vecini={evaluare['acop_vecini']}, "
              f"top9={evaluare['acop_top9']}")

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

    toate_metricile["acoperire"] = tabel_acoperire(rezultate)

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

    with open(EVALUARE , "w", encoding="utf-8") as f:
        json.dump({"rezultate": rezultate, "metrici": metrici}, f, ensure_ascii=False, indent=2)
    print("\nSalvat în", EVALUARE / "evaluare_retrieval.json")
    print("\nSalvat în", EVALUARE)
            
