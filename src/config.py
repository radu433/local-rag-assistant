from pathlib import Path

PROIECT = Path(__file__).parent.parent   

PDF       = PROIECT / "input" / "Tutorial_EDIT.pdf"
PAGINI    = PROIECT / "json" / "pagini.json"
CHUNKURI  = PROIECT / "json" / "chunkuri.json"
VECTORI   = PROIECT / "output" / "vectori.npy"
CHROMA_DB = PROIECT / "database"
INTREBARI = PROIECT / "json" / "intrebari.json" 
OUTPUT =PROIECT /"output"