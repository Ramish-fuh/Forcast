from pathlib import Path
import os
import re
import nbformat
import certifi
from nbclient import NotebookClient


root = Path(__file__).resolve().parent
notebook_path = root / "Sub" / "Assignment04.ipynb"
key_source = root.parent / "3" / "Data and Script 3" / "H03a_trend.R"
match = re.search(r'fredr_set_key\("([^"]+)"\)', key_source.read_text())
if not match:
    raise RuntimeError("A FRED API key was not found in the prior course script.")

os.environ["FRED_API_KEY"] = match.group(1)
os.environ["MPLCONFIGDIR"] = str(root / ".mplconfig")
os.environ["PYTHONPATH"] = str(root / ".python_packages")
os.environ["JUPYTER_PATH"] = str(root / ".jupyter")
os.environ["SSL_CERT_FILE"] = certifi.where()

nb = nbformat.read(notebook_path, as_version=4)
client = NotebookClient(
    nb,
    timeout=900,
    kernel_name="assignment4",
    resources={"metadata": {"path": str(notebook_path.parent)}},
    allow_errors=False,
)
client.execute()
nbformat.write(nb, notebook_path)
print(f"Executed notebook saved: {notebook_path}")
