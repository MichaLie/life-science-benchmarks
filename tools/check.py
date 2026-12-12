"""Run the same read-only suite locally and on a pull request. Never refresh the files under review."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base',help='Git revision before the proposed edits')
args=parser.parse_args()
python=sys.executable
commands=[
    [python,'audit.py']+(['--base',args.base] if args.base else []),
    [python,'verify.py'],
    [python,'-m','unittest','discover','-s','tests','-v'],
    ['npm','test']
]
for command in commands:
    print('Running',*command,flush=True)
    status=subprocess.run(command,cwd=ROOT)
    if status.returncode:
        sys.exit(status.returncode)
print('Consistency checks passed. Independent scientific review is recorded separately.')
