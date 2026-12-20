import ollama
import numpy as np

def cosinus(a,b):
    return np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b))

propozitii = [
    # Grupa A: același sens, cuvinte diferite
    "search_document: Paracetamolul se păstrează la temperatura camerei.",            # 0
    "search_document: Acetaminofenul trebuie depozitat la 15-25 de grade.",           # 1

    # Grupa B: aceeași idee, altă limbă
    "search_document: Escobar s-a căsătorit în 1976.",                                # 2
    "search_document: Escobar got married in 1976.",                                  # 3

    # Grupa C: CAPCANĂ, aceleași cuvinte, sens opus
    "search_document: Vaccinul trebuie păstrat în frigider.",                         # 4
    "search_document: Vaccinul nu trebuie păstrat în frigider.",                      # 5

    # Grupa D: CAPCANĂ, același cuvânt, alt sens
    "search_document: Banca mi-a aprobat creditul.",                                  # 6
    "search_document: M-am așezat pe banca din parc.",                                # 7

    # Grupa E: întrebare și pasajul care îi răspunde (exact ca în RAG)
    "search_document: Câți copii a avut Escobar?",                                    # 8
    "search_document: Împreună ei urmau să aibă 2 copii: Juan Pablo și Manuela.",     # 9

    # Grupa F: fără legătură cu nimic
    "search_document: Echipa a câștigat meciul aseară.",                              # 10
]

intrebari=[
   "search_query: Cum se tine paracetamolul?",
   "search_query: ce am facut in parc azi?"
]

vector_intrebare=ollama.embed(
    model="nomic-embed-text",
    input=intrebari          # REPARAT: toată lista, nu doar intrebari[0]
)

vector_propozitii=ollama.embed(
    model="nomic-embed-text",
    input=propozitii
)

scor = np.zeros((len(intrebari), len(propozitii)))

for j, intrebare in enumerate(intrebari):          # REPARAT: despachetăm (index, întrebare)
    for i, prop in enumerate(propozitii):
        # REPARAT: luăm vectorii din .embeddings
        scor[j][i]=cosinus(vector_intrebare.embeddings[j],vector_propozitii.embeddings[i])

    # REPARAT: sortarea și afișarea sunt ÎN bucla peste întrebări,
    # deci fiecare întrebare are propriul top 3
    indici = np.argsort(scor[j])[::-1]

    print(f"\nÎntrebare: '{intrebare}'")
    for k in indici[:3]:                      # k = poziția propoziției în lista originală
        # REPARAT: scor[j][k], adică scorurile întrebării curente, nu mereu scor[0]
        print(f"Propoziție: '{propozitii[k]}' - Scor: {scor[j][k]:.4f}")