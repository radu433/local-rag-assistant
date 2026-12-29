import re
import json
from config import OUTPUT,MAX_CARACTERE

CONFIGURATII = ["top3", "top5", "top9"]
EXPRESII_REFUZ=["i don't know", "i do not know"]

RANDURI = [
    # (cheie, eticheta, format)
    ("refuz_capcane",    "refuz corect la capcane",   "{:.0%}"),
    ("refuz_normale",    "refuz greșit la normale",   "{:.0%}"),
    ("cu_citare",        "răspunsuri cu citare",      "{:.0%}"),
    ("citare_stricta",   "citare corectă (strict)",   "{:.0%}"),
    ("citare_toleranta", "citare corectă (tolerant)", "{:.0%}"),
    ("citare_context",   "citare din context",        "{:.0%}"),
    ("tokeni_prompt",    "tokeni prompt (medie)",     "{:.0f}"),
    ("timp_mediu",       "timp mediu (s)",            "{:.1f}"),
    ("trunchiate",       "trunchiate",                "{}"),
]



TIPAR_PAGINI = re.compile(
    r"pages?(?:\s+numbers?)?(?:\s+used)?(?:\s+(?:is|are))?:?\s+"
    r"([\d\s,\-–]+(?:\s*(?:,\s*)?and\s+(?:page\s+)?[\d\-–]+)*)",
    re.IGNORECASE,
)

def este_refuz(raspuns):
    return any(e in raspuns.lower() for e in EXPRESII_REFUZ)

def pagini_citate(raspuns):
    pagini = set()
    for m in TIPAR_PAGINI.finditer(raspuns):
        for inceput, sfarsit in re.findall(r"(\d+)(?:\s*[-–]\s*(\d+))?", m.group(1)):
            a = int(inceput)
            b = int(sfarsit) if sfarsit else a
            pagini.update(range(a, b + 1))
    return pagini

def in_context(pagina,pagini_context):
    return any(a<=pagina<=b for a,b in pagini_context)

def citare_stricta(citate,r):
    if not citate or not r["pagini"]:
        return None
    return bool(citate & set(r["pagini"]))

def citare_din_context(citate, r):
    if not citate:
        return None
    return all(in_context(p, r["pagini_context"]) for p in citate)

def citare_toleranta(citate, r):
    if not citate or not r["pagini"]:
        return None
    for a, b in r["pagini_context"]:
        cita_aici = any(a <= p <= b for p in citate)
        referinta_aici = any(a <= q <= b for q in r["pagini"])
        if cita_aici and referinta_aici:
            return True
    return bool(citate & set(r["pagini"])) 

def medie(valori):
    valide = [v for v in valori if v is not None]
    if not valide:
        return None
    return sum(valide) / len(valide)

def noteaza_fisier(cale):
    with open(cale, "r", encoding="utf-8") as f:
        raspunsuri = json.load(f)

    normale = [r for r in raspunsuri if r["dificultate"] != "fara_raspuns"]
    capcane = [r for r in raspunsuri if r["dificultate"] == "fara_raspuns"]

    stricte, tolerante, din_context, cu_citare = [], [], [], []
    for r in normale:
        citate = pagini_citate(r["raspuns"])
        cu_citare.append(bool(citate))
        stricte.append(citare_stricta(citate, r))
        tolerante.append(citare_toleranta(citate, r))
        din_context.append(citare_din_context(citate, r))

    return {
        "refuz_capcane":    medie([este_refuz(r["raspuns"]) for r in capcane]),
        "refuz_normale":    medie([este_refuz(r["raspuns"]) for r in normale]),
        "cu_citare":        medie(cu_citare),
        "citare_stricta":   medie(stricte),
        "citare_toleranta": medie(tolerante),
        "citare_context":   medie(din_context),
        "tokeni_prompt":    medie([r["tokeni_prompt"] for r in raspunsuri]),
        "timp_mediu":       medie([r["timp_citire"] + r["timp_generare"] for r in raspunsuri]),
        "trunchiate":       sum(r["trunchiat"] for r in raspunsuri),
    }
if __name__ == "__main__":
    rezultate = {}
    for nume in CONFIGURATII:
        cale = OUTPUT / f"raspunsuri_{MAX_CARACTERE}_{nume}.json"
        rezultate[nume] = noteaza_fisier(cale)

    print(f"{'':<27}" + "".join(f"{nume:>8}" for nume in CONFIGURATII))
    for cheie, eticheta, fmt in RANDURI:
        celule = ""
        for nume in CONFIGURATII:
            v = rezultate[nume][cheie]
            celule += f"{'-' if v is None else fmt.format(v):>8}"
        print(f"{eticheta:<27}" + celule)

    with open(OUTPUT / f"notare_{MAX_CARACTERE}.json", "w", encoding="utf-8") as f:
        json.dump(rezultate, f, ensure_ascii=False, indent=2)
    print("\nSalvat în", OUTPUT / f"notare_{MAX_CARACTERE}.json")