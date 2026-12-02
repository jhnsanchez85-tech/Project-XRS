"""Process adapter for the verified original Mendeley v2.1 package."""
import json
import os
from pathlib import Path
import subprocess
from threading import BoundedSemaphore


class ScienceInputError(Exception):
    """Safe input-schema error, never an original-engine diagnostic."""


class DepositedAdapter:
    def __init__(self, root, python):
        self.root = Path(root)
        self.python = python
        self.capacity = BoundedSemaphore(1)

    def call(self, mode, payload=None):
        if not self.capacity.acquire(blocking=False):
            raise RuntimeError('Scientific worker is busy')
        try:
            run = subprocess.run([self.python, str(Path(__file__).with_name('deposited_worker.py')),
                                  str(self.root), mode],
                                 input=json.dumps(payload, allow_nan=False) if payload is not None else None,
                                 capture_output=True, text=True, timeout=300 if mode == 'check' else 60,
                                 env={**{key: value for key, value in os.environ.items() if key.upper() in (
                                     'PATH', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'HOME', 'USERPROFILE',
                                     'APPDATA', 'LOCALAPPDATA', 'LANG', 'LC_ALL')},
                                      'MPLBACKEND': 'Agg', 'PYTHONDONTWRITEBYTECODE': '1'})
            output = json.loads(run.stdout)
            if run.returncode == 2 and mode == 'recommend' and 'input_error' in output:
                raise ScienceInputError(output['input_error'])
            if run.returncode or 'result' not in output:
                raise RuntimeError('Scientific worker failed')
            return output['result']
        finally:
            self.capacity.release()

    def check(self):
        return self.call('check')

    def recommend(self, scenario):
        return self.call('recommend', scenario)
