import json
from config import PROIECT,OUTPUT,MAX_CARACTERE
from judge import judeca_corectitudine

CALIBRARE=PROIECT/"json"/"calibrare.json"
STRICATE=PROIECT/"json"/"stricate.json"
CONFIGURATII=["top3","top5","top9"]
VERDICTE=["correct","partial","incorrect"]


def incarca(cale):
    with open(cale,"r",encoding="utf-8") as f:
        return json.load(f)


def verdicte_judge():
    # dicționar (configuratie, id) -> verdictul judge-ului
    verdicte={}
    for nume in CONFIGURATII:
        for j in incarca(OUTPUT/f"judecati_{MAX_CARACTERE}_{nume}.json"):
            verdicte[(nume,j["id"])]=j
    return verdicte


def compara(calibrare,verdicte):
    perechi=[]
    for c in calibrare:
        j=verdicte[(c["configuratie"],c["id"])]
        perechi.append((c,j))

    exacte=0
    binare=0
    matrice={a:{b:0 for b in VERDICTE} for a in VERDICTE}
    dezacorduri=[]

    for c,j in perechi:
        nota=c["nota_mea"]
        verdict=j["verdict"]
        if verdict in VERDICTE:
            matrice[nota][verdict]+=1
        if nota==verdict:
            exacte+=1
        else:
            dezacorduri.append((c,j))
        if (nota=="correct")==(verdict=="correct"):
            binare+=1

    n=len(perechi)
    print(f"Acord exact:  {exacte}/{n} ({exacte/n:.0%})")
    print(f"Acord binar:  {binare}/{n} ({binare/n:.0%})   (correct vs nu e correct)")

    print("\nMatrice de confuzie (rânduri = referința, coloane = judge):")
    print(f"{'':<12}"+"".join(f"{v:>11}" for v in VERDICTE))
    for a in VERDICTE:
        print(f"{a:<12}"+"".join(f"{matrice[a][b]:>11}" for b in VERDICTE))

    print(f"\nDezacorduri ({len(dezacorduri)}):")
    for c,j in dezacorduri:
        print(f"  nr.{c['nr']} {c['configuratie']} {c['id']}: referința={c['nota_mea']}, judge={j['verdict']}")
        print(f"     motiv judge: {j['motiv']}")

    return {"n":n,"acord_exact":exacte/n,"acord_binar":binare/n,"matrice":matrice}


def testeaza_stricate(stricate):
    prinse=0
    pe_tip={}
    for s in stricate:
        nota=judeca_corectitudine(s)
        prins=nota["verdict"]!="correct"
        if prins:
            prinse+=1

        tip=s["tip_eroare"]
        if tip not in pe_tip:
            pe_tip[tip]=[0,0]
        pe_tip[tip][0]+=prins
        pe_tip[tip][1]+=1

        semn="prins " if prins else "RATAT "
        print(f"  {semn} {s['id']} ({tip}): {nota['verdict']:<10} | {nota['motiv'][:70]}")

    n=len(stricate)
    print(f"\nErori prinse: {prinse}/{n} ({prinse/n:.0%})")
    for tip,(p,total) in pe_tip.items():
        print(f"  {tip:<15} {p}/{total}")

    return {"n":n,"prinse":prinse,"pe_tip":pe_tip}


if __name__=="__main__":
    print("=== 1. Răspunsuri reale: judge vs referință ===\n")
    rezultat_calibrare=compara(incarca(CALIBRARE),verdicte_judge())

    print("\n=== 2. Răspunsuri stricate: câte erori prinde judge-ul ===\n")
    rezultat_stricate=testeaza_stricate(incarca(STRICATE))

    with open(OUTPUT/f"calibrare_{MAX_CARACTERE}.json","w",encoding="utf-8") as f:
        json.dump({"calibrare":rezultat_calibrare,"stricate":rezultat_stricate},f,ensure_ascii=False,indent=2)
    print("\nSalvat în",OUTPUT/f"calibrare_{MAX_CARACTERE}.json")