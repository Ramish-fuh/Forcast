from pathlib import Path
import nbformat
from nbclient import NotebookClient

root=Path(__file__).resolve().parent
path=root/'Sub'/'Assignment06.ipynb'
nb=nbformat.read(path,as_version=4)
NotebookClient(nb,timeout=1200,kernel_name='python3',resources={'metadata':{'path':str(path.parent)}},allow_errors=False).execute()
nbformat.write(nb,path)
print(path)
