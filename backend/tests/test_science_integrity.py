import hashlib
import json
from types import SimpleNamespace
from app import science


def test_tampered_or_untrusted_manifest_fails_closed(tmp_path,monkeypatch):
    (tmp_path/'manifest.json').write_text('{"version":"2.1","files":{}}')
    cfg=SimpleNamespace(artifact_directory=str(tmp_path),artifact_manifest_sha256='wrong')
    monkeypatch.setattr(science,'settings',lambda:cfg)
    engine=science.FrozenEngine();engine.load()
    assert engine.adapter is None
    assert engine.fingerprint is None


def test_artifact_bytes_are_checked_before_adapter_execution(tmp_path,monkeypatch):
    files={name:'not-the-real-hash' for name in ('adapter.py','canonical.json','ranking.json','gold-standard.json')}
    raw=json.dumps({'version':'2.1','files':files}).encode()
    (tmp_path/'manifest.json').write_bytes(raw)
    (tmp_path/'adapter.py').write_text('raise RuntimeError("must not execute")')
    cfg=SimpleNamespace(artifact_directory=str(tmp_path),artifact_manifest_sha256=hashlib.sha256(raw).hexdigest())
    monkeypatch.setattr(science,'settings',lambda:cfg)
    engine=science.FrozenEngine();engine.load()
    assert engine.adapter is None


def test_rdf_subject_lookup_does_not_fetch_remote_resources(tmp_path):
    from app.knowledge import public_evidence
    path=tmp_path/'public.ttl'
    path.write_text('<urn:decision:one> <urn:public:source> "Reviewed public source" .')
    assert public_evidence(path,'urn:decision:one')==[{'predicate':'urn:public:source','object':'Reviewed public source'}]
    assert public_evidence(path,'https://untrusted.invalid/subject')==[]
