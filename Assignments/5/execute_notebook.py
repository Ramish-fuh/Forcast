from pathlib import Path
import os
import nbformat
from nbclient import NotebookClient

root = Path(__file__).resolve().parent
path = root / "Sub" / "Assignment05.ipynb"
nb = nbformat.read(path, as_version=4)
client = NotebookClient(
    nb,
    timeout=600,
    kernel_name="python3",
    resources={"metadata": {"path": str(path.parent)}},
    allow_errors=False,
)
client.execute()
nbformat.write(nb, path)
print(path)
