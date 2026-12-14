"""Execute every notebook in memory without saving it

    python scripts/verify_notebooks.py
"""
import os
from pathlib import Path
import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'notebooks'
os.environ['MPLBACKEND'] = 'Agg'

for path in sorted(WORK.glob('*.ipynb')):
    nb = nbformat.read(str(path), as_version=4)
    nbformat.validate(nb)
    code_count = sum(cell.cell_type == 'code' for cell in nb.cells)
    if code_count:
        NotebookClient(nb, timeout=90, kernel_name='python3',
                       resources={'metadata': {'path': str(WORK)}}).execute()
    print(f'PASS {path.name} ({code_count} code cells)')

print('All notebooks validated and executed successfully')
