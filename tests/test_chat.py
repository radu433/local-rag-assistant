from ollama import chat

modele = ["hf.co/unsloth/Qwen3.5-2B-GGUF:UD-Q4_K_XL", "qwen3.5:2b"]   # REPARAT: nume la plural, e o listă

# NOU: paragraful citit cu with, fișierul se închide singur
with open("paragraf_ro.txt", "r", encoding="utf-8") as fisier:
    paragraf = fisier.read()

# NOU: 3 tipuri diferite de sarcini
l = [
    "Care este capitala Australiei?",
    "Un tren pleacă la 14:30 și merge 2 ore și 45 de minute. La ce oră ajunge?",
    "Rezumă textul următor într-o propoziție:\n" + paragraf,
]

# REPARAT: modelele în bucla exterioară, întrebările în cea interioară
for j in range(len(modele)):

    print("\n==============================")
    print("MODEL:", modele[j])                 # NOU: știm ce model răspunde
    print("==============================")

# încarcă modelul în RAM; nu afișăm nimic
    chat(model=modele[j], messages=[{"role": "user", "content": "Salut"}], think=False)

    for i in range(len(l)):
        message =[
        { "role" : "system", "content" : "Răspunde în română, concis."},   # REPARAT: system prompt neutru
        {"role": "user","content" : l[i]}                                    # REPARAT: întrebarea curentă
        ]

        response= chat(model=modele[j],messages=message, think=False, options={"temperature": 0
                                                                   })

        print("\nÎntrebare", i + 1)                                          # NOU: știm la ce întrebare e răspunsul
        print(response.message.content)
        print("tokeni_generați pe raspuns :", response.eval_count)
        print("durata  raspuns (s):", response.eval_duration/1e9)
        print("raspuns tokeni/secunda:", response.eval_count/(response.eval_duration/1e9))