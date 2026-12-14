"""Run all reproduction scripts, tests and notebooks; write the record to validation/

    python scripts/validate_research.py
"""
from pathlib import Path
import subprocess
import sys
import platform
import hashlib
import importlib.metadata
import datetime

ROOT=Path(__file__).resolve().parents[1]
VAL=ROOT/'validation'
VAL.mkdir(exist_ok=True)
checks=[
    ("baseline reproduction", [sys.executable, 'scripts/reproduce_corrected.py'], 'baseline_console.txt'),
    ("automated tests", [sys.executable, '-m', 'pytest', '-q'], 'pytest_console.txt'),
    ("notebook execution", [sys.executable, 'scripts/verify_notebooks.py'], 'notebooks_console.txt'),
]
lines=["Compute permits Spring 2026 validation record",
       "Date (UTC): "+datetime.datetime.now(datetime.timezone.utc).isoformat(),
       "Python: "+sys.version.split()[0], "Platform: "+platform.platform()]
for package in ['numpy','pandas','scipy','matplotlib','pytest','nbclient','nbformat']:
    try: version=importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError: version='not installed'
    lines.append(f"Dependency {package}: {version}")
failures=[]
for name, command, log in checks:
    print(f"Checking: {name} ...", flush=True)
    run=subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (VAL/log).write_text(run.stdout,encoding='utf-8')
    lines.append(f"{name}: {'PASS' if run.returncode==0 else 'FAIL'} (exit {run.returncode}; {log})")
    if name=='automated tests' and run.returncode==0:
        lines.extend(line.strip() for line in run.stdout.splitlines() if 'passed' in line)
    if name=='notebook execution':
        lines.extend(line.strip() for line in run.stdout.splitlines() if line.startswith('PASS '))
    if run.returncode:
        failures.append(name)
        break

if not failures:
    files=sorted(list((ROOT/'outputs/tables').glob('*.csv')) + list((ROOT/'outputs/figures').glob('*.png')))
    lines.append(f"Output files checked: {len(files)} CSV and PNG files")
    lines.append("SHA-256 checksums for reproducibility:")
    for f in files:
        digest=hashlib.sha256(f.read_bytes()).hexdigest()
        lines.append(f"  {f.relative_to(ROOT)} {digest}")
(VAL/'validation_output.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('\n'.join(lines[:17]),flush=True)
if failures:
    raise SystemExit('Validation failed: '+', '.join(failures))
