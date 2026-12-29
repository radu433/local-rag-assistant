"""Rulare unică pe setul de validare, cu configurația finală (top 3).

Folosește funcțiile din pipeline fără să le modifice și salvează în fișiere *_validare_*.
Reluarea continuă de unde a rămas; nu regenerează răspunsurile existente.
"""
import json
import numpy as np
from cautare import cauta, construirea_promptului
from config import CHUNKURI, OUTPUT, PROIECT, VECTORI
from evaluare_retrival import evalueaza, rezumat
from generare_raspunsuri import CONFIGURATII, genereaza
from judge import judeca_corectitudine
from notare import RANDURI, noteaza_fisier

NUME = "top3"
SET_VALIDARE = PROIECT / "json" / "set_validare.json"
RETRIEVAL = OUTPUT / "evaluare_validare.json"
RASPUNSURI = OUTPUT / f"raspunsuri_validare_{NUME}.json"
NOTARE = OUTPUT / f"notare_validare_{NUME}.json"
JUDECATI = OUTPUT / f"judecati_validare_{NUME}.json"


def incarca(cale):
    with open(cale, "r", encoding="utf-8") as f:
        return json.load(f)


def salveaza(date, cale):
    with open(cale, "w", encoding="utf-8") as f:
        json.dump(date, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    intrebari = incarca(SET_VALIDARE)
    chunkuri = incarca(CHUNKURI)
    vectori = np.load(VECTORI)

    print("=== 1. Retrieval ===")
    rezultate = evalueaza(intrebari, vectori, chunkuri)
    salveaza({"rezultate": rezultate, "metrici": rezumat(rezultate)}, RETRIEVAL)

    print("\n=== 2. Generare ===", flush=True)
    lista = incarca(RASPUNSURI) if RASPUNSURI.exists() else []
    facute = {r["id"] for r in lista}
    for q in intrebari:
        if q["id"] in facute:
            continue
        context = [c for _, c in cauta(q["intrebare"], vectori, chunkuri, k=CONFIGURATII[NUME])]
        rezultat = genereaza(construirea_promptului(q["intrebare"], context))
        lista.append({
            "id": q["id"],
            "dificultate": q["dificultate"],
            "intrebare": q["intrebare"],
            "raspuns_referinta": q["raspuns_referinta"],
            "pagini": q["pagini"],
            "pagini_context": [[c["pagina_start"], c["pagina_end"]] for c in context],
            **rezultat,
        })
        salveaza(lista, RASPUNSURI)
        print(f"{q['id']}: {rezultat['raspuns']!r}", flush=True)

    print("\n=== 3. Notare ===")
    note = noteaza_fisier(RASPUNSURI)
    salveaza(note, NOTARE)
    for cheie, eticheta, fmt in RANDURI:
        print(f"{eticheta:<27}{'-' if note[cheie] is None else fmt.format(note[cheie]):>8}")

    print("\n=== 4. Judge ===", flush=True)
    judecati = [j for j in (incarca(JUDECATI) if JUDECATI.exists() else []) if j["verdict"] != "eroare"]
    facute = {j["id"] for j in judecati}
    for r in lista:
        if r["dificultate"] == "fara_raspuns" or r["id"] in facute:
            continue
        nota = judeca_corectitudine(r)
        judecati.append({"id": r["id"], "dificultate": r["dificultate"], **nota})
        salveaza(judecati, JUDECATI)
        print(f"{r['id']}: {nota['verdict']:<10} | {nota['motiv']}", flush=True)
