"""Exit nonzero until every installed canonical case passes. Never produces scores."""
from app.science import FrozenEngine

engine=FrozenEngine()
engine.load()
if engine.adapter is None:
    raise SystemExit('BLOCKED: '+engine.reason)
print('Installed canonical cases passed. Manifest: '+engine.fingerprint)
print('The original full benchmark must also be reproduced before scientific release.')
