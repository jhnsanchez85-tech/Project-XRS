"""Boundary/security fixtures only; real fidelity is checked with the deposited harness."""
import base64
import hashlib
import io
import json
import tarfile
from types import SimpleNamespace
import pytest
from app.deposited import DepositedAdapter, ScienceInputError
from app.deposited_worker import operational_row, InputInvalid, TEXT_FIELDS, NUMBER_FIELDS
from install_deposited import install


class Column(list):
    def astype(self, _):
        return self


def valid_input():
    context = {key: 'Declared input' for key in TEXT_FIELDS}
    context.update({key: '0' for key in NUMBER_FIELDS})
    context.update(project_type='software_development', phase='Planning', risk_type='schedule',
                   risk_impact='High', risk_urgency='High', budget_flexibility='Low', vendor_dependency='Low')
    vocabulary = {key: Column([value]) for key, value in context.items()}
    return {'context': context, 'risks': [{'name': 'Technical test only', 'probability': 0.4}],
            'constraints': {}}, vocabulary


def test_operational_namespace_is_deterministic_and_never_a_benchmark_identifier():
    payload, vocabulary = valid_input()
    one = operational_row(payload, vocabulary)
    two = operational_row(payload, vocabulary)
    assert one['scenario_id'] == two['scenario_id']
    assert one['scenario_id'].startswith('OP-')
    assert not any(char.isdigit() for char in one['scenario_id'])
    assert one['source_type'] == 'user_operational_input'


def test_unsupported_constraints_and_multiple_risks_are_not_silently_ignored():
    payload, vocabulary = valid_input()
    payload['constraints'] = {'hard_constraints': 'unrecognized_rule'}
    with pytest.raises(InputInvalid, match='Unsupported frozen constraint'):
        operational_row(payload, vocabulary)
    payload['constraints'] = {}
    payload['risks'] *= 2
    with pytest.raises(InputInvalid, match='exactly one'):
        operational_row(payload, vocabulary)


def test_nonfinite_context_is_rejected_before_original_execution():
    payload, vocabulary = valid_input()
    payload['context']['resource_capacity'] = 'NaN'
    with pytest.raises(InputInvalid, match='finite'):
        operational_row(payload, vocabulary)


def test_scientific_process_does_not_inherit_database_credentials(monkeypatch, tmp_path):
    monkeypatch.setenv('DATABASE_URL', 'private-test-marker')
    monkeypatch.setenv('SUPABASE_SERVICE_ROLE_KEY', 'private-test-marker')
    captured = {}
    def run(*args, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(returncode=2, stdout=json.dumps({'input_error': 'Required engine context fields: phase'}))
    monkeypatch.setattr('app.deposited.subprocess.run', run)
    with pytest.raises(ScienceInputError, match='phase'):
        DepositedAdapter(tmp_path, 'isolated-python').recommend({})
    assert 'DATABASE_URL' not in captured['env']
    assert 'SUPABASE_SERVICE_ROLE_KEY' not in captured['env']
    assert captured['timeout'] == 60


def archive(tmp_path, names):
    source = tmp_path / 'private.b64'
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode='w:xz') as tar:
        for name, value in names.items():
            info = tarfile.TarInfo(name)
            info.size = len(value)
            tar.addfile(info, io.BytesIO(value))
    source.write_bytes(base64.b64encode(data.getvalue()))
    return source


def test_build_install_rejects_traversal_before_writing(tmp_path):
    source = archive(tmp_path, {'../escape.py': b'not executable'})
    destination = tmp_path / 'scientific'
    with pytest.raises(ValueError, match='Unsafe'):
        install(source, destination, '0' * 64)
    assert not destination.exists()
    assert not (tmp_path / 'escape.py').exists()


def test_build_install_rejects_a_tampered_original_before_writing(tmp_path):
    manifest = {'format': 'projectxrs-mendeley-v2.1', 'version': '2.1',
                'files': {'engine.py': hashlib.sha256(b'original').hexdigest()}}
    raw = json.dumps(manifest).encode()
    source = archive(tmp_path, {'manifest.json': raw, 'engine.py': b'tampered'})
    destination = tmp_path / 'scientific'
    with pytest.raises(ValueError, match='integrity mismatch'):
        install(source, destination, hashlib.sha256(raw).hexdigest())
    assert not destination.exists()
