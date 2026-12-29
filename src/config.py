from pathlib import Path

PROIECT = Path(__file__).parent.parent   

MAX_CARACTERE = 1000

PDF       = PROIECT / "input" / "Tutorial_EDIT.pdf"
PAGINI    = PROIECT / "json" / "pagini.json"
CHUNKURI = PROIECT / "json" / f"chunkuri_{MAX_CARACTERE}.json"
VECTORI  = PROIECT / "output" / f"vectori_{MAX_CARACTERE}.npy"
CHROMA_DB = PROIECT / "database"
INTREBARI = PROIECT / "json" / "intrebari.json" 
EVALUARE = PROIECT / "output" / f"evaluare_{MAX_CARACTERE}.json"
OUTPUT = PROIECT / "output"