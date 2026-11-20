from pathlib import Path
import nbformat
from nbclient import NotebookClient

root = Path(__file__).resolve().parent
path = root / "Sub" / "Assignment07.ipynb"
nb = nbformat.read(path, as_version=4)
client = NotebookClient(nb, timeout=1200, kernel_name="python3", resources={"metadata": {"path": str(root)}})
client.execute()
nbformat.write(nb, path)
print(path)
