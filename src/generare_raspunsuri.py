from ollama import chat
from cautare import construirea_promptului,MODEL,cauta
import numpy as np
import json
from config import VECTORI,CHUNKURI,INTREBARI,OUTPUT,MAX_CARACTERE
OPTIUNI = {"temperature": 0, "num_ctx": 4096, "num_predict": 200}
CONFIGURATII = {"top3": 3, "top5": 5, "top9": 9}


def genereaza(mesaje):
    r=chat(model=MODEL,messages=mesaje,think=False,options={"temperature": 0, "num_ctx": 4096, "num_predict": 200},)
    raspunsuri={"raspuns":r.message.content,"tokeni_prompt":r.prompt_eval_count,"tokeni_raspuns":r.eval_count,"timp_citire":r.prompt_eval_duration/1e9,"timp_generare":r.eval_duration/1e9,"trunchiat":r.done_reason=="length"}
    return raspunsuri    

if __name__=="__main__":
    vectori=np.load(VECTORI)

    with open(CHUNKURI,"r",encoding="utf-8") as f:
        chunkuri=json.load(f)

    with open(INTREBARI,"r",encoding="utf-8") as g:
            intrebari=json.load(g)

    for nume, k in CONFIGURATII.items():
        cale = OUTPUT / f"raspunsuri_{MAX_CARACTERE}_{nume}.json"
        if cale.exists():
            with open(cale, "r", encoding="utf-8") as f:
                lista = json.load(f)
        else:
            lista = []
        facute = {r["id"] for r in lista}
        print(f"\n=== {nume}: {len(facute)} deja făcute, {len(intrebari) - len(facute)} rămase ===")

        for q in intrebari:
            if q["id"] in facute:
                continue

            rezultate = cauta(q["intrebare"], vectori, chunkuri, k=k)
            context = [c for _, c in rezultate]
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

            with open(cale, "w", encoding="utf-8") as f:
                json.dump(lista, f, ensure_ascii=False, indent=2)

            timp = rezultat["timp_citire"] + rezultat["timp_generare"]
            print(f"{nume} {q['id']}: {timp:5.1f}s | {rezultat['raspuns'][:80]!r}")
    