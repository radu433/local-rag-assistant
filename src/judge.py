from ollama import chat
from config import MAX_CARACTERE,OUTPUT
import json
import sys

JUDGE_MODEL = "qwen3:4b"
OPTIUNI = {"temperature": 0, "num_ctx": 4096, "num_predict": 300}

CONFIGURATII = ["top3", "top5", "top9"]

PROMPT_CORECTITUDINE = """You are a strict grader. You check answers to questions about the Python Tutorial.
You receive a question, a reference answer, and an answer to grade.
Compare the MEANING of the answer to grade with the reference answer.

Rules:
- "correct": the answer contains the main point of the reference answer and does not contradict it.
- "partial": the answer is on the right topic, but misses an essential part of the reference answer, or contains a minor error or a confusing statement.
- "incorrect": the answer contradicts the reference answer, answers a different question, or says it does not know.

Also:
- Extra information that is not in the reference answer is fine, as long as it is true and does not change the main point.
- If the answer recommends a different solution than the reference answer, it is not "correct".
- Ignore page numbers, style, and length.
- If the answer states the opposite of the reference answer on the main point, it is "incorrect", even if other parts are right.
Reply ONLY with JSON in this form:
{"motiv": "<one short sentence explaining the verdict>", "verdict": "correct" | "partial" | "incorrect"}"""

SCHEMA = {
    "type": "object",
    "properties": {
        "motiv": {"type": "string"},
        "verdict": {"type": "string", "enum": ["correct", "partial", "incorrect"]},
    },
    "required": ["motiv", "verdict"],
}
CAZURI_TEST = [
    ("top3", "U01", None, "correct"),
    ("top5", "M04", None, "partial/incorrect"),
    ("top3", "U08", None, "incorrect"),
    ("top3", "U02", "You create an empty set with {}. This is on page 37.", "incorrect"),
    ("top3", "M01", "Because the unary minus has higher precedence than **, so -3**2 is (-3)**2. This is on page 10.", "incorrect"),
]

def judeca_corectitudine(r):

    continut = (
        f"Question: {r['intrebare']}\n\n"
        f"Reference answer: {r['raspuns_referinta']}\n\n"
        f"Answer to grade: {r['raspuns']}"
    )
    mesaje = [
        {"role": "system", "content": PROMPT_CORECTITUDINE},
        {"role": "user", "content": continut},
    ]
    raspuns = chat(model=JUDGE_MODEL, messages=mesaje, format=SCHEMA,
                   think=False, options=OPTIUNI)
    timp = (raspuns.prompt_eval_duration + raspuns.eval_duration) / 1e9

    try:
        nota = json.loads(raspuns.message.content)
        verdict, motiv = nota["verdict"], nota["motiv"]
    except (json.JSONDecodeError, KeyError):
        verdict, motiv = "eroare", raspuns.message.content

    return {"verdict": verdict, "motiv": motiv, "timp": timp}


def incarca(cale):
    with open(cale, "r", encoding="utf-8") as f:
        return json.load(f)


def ruleaza_test():
    for nume, id_intrebare, raspuns_fals, asteptat in CAZURI_TEST:
        raspunsuri = incarca(OUTPUT / f"raspunsuri_{MAX_CARACTERE}_{nume}.json")
        r = next(x for x in raspunsuri if x["id"] == id_intrebare)

        eticheta = ""
        if raspuns_fals is not None:
            r = dict(r)          
            r["raspuns"] = raspuns_fals
            eticheta = " [stricat]"

        nota = judeca_corectitudine(r)
        print(f"{nume} {id_intrebare}{eticheta}: {nota['verdict']:<10} (așteptat: {asteptat}) "
              f"{nota['timp']:.1f}s\n   motiv: {nota['motiv']}\n")


def ruleaza_tot():
    for nume in CONFIGURATII:
        raspunsuri = incarca(OUTPUT / f"raspunsuri_{MAX_CARACTERE}_{nume}.json")
        cale = OUTPUT / f"judecati_{MAX_CARACTERE}_{nume}.json"
        lista = incarca(cale) if cale.exists() else []
        lista = [j for j in lista if j["verdict"] != "eroare"]  # erorile se rejudecă
        facute = {j["id"] for j in lista}
        normale = [r for r in raspunsuri if r["dificultate"] != "fara_raspuns"]
        print(f"\n=== {nume}: {len(facute)} deja judecate, {len(normale) - len(facute)} rămase ===")
        for r in normale:
            if r["id"] in facute:
                continue
            nota = judeca_corectitudine(r)
            lista.append({"id": r["id"], "dificultate": r["dificultate"], **nota})

            with open(cale, "w", encoding="utf-8") as f:
                json.dump(lista, f, ensure_ascii=False, indent=2)
            print(f"{nume} {r['id']}: {nota['verdict']:<10} {nota['timp']:5.1f}s | {nota['motiv'][:70]}")


if __name__ == "__main__":
    chat(model=JUDGE_MODEL, messages=[{"role": "user", "content": "Hi"}], think=False, options=OPTIUNI)
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        ruleaza_test()
    else:
        ruleaza_tot()