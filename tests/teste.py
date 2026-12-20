import json
import pymupdf


doc=pymupdf.open("Tutorial_EDIT.pdf")
tabel=doc.get_toc()
with open("pagini.json","r",encoding="utf-8") as f:
    y=json.load(f)

for obiect in y:
    print(obiect["sectiune"])