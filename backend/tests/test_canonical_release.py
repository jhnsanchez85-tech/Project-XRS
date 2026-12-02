import os
import pytest
from app.science import FrozenEngine


@pytest.mark.skipif(not os.getenv('ARTIFACT_MANIFEST_SHA256'), reason='Authentic frozen v2.1 artifacts and independent manifest trust pin are missing')
def test_authentic_release_canonical_outputs():
    engine=FrozenEngine()
    engine.load()
    assert engine.adapter is not None, engine.reason
    assert engine.fingerprint==os.environ['ARTIFACT_MANIFEST_SHA256']
