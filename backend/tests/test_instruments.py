import json
from types import SimpleNamespace
from app import instruments as module


def test_only_approved_english_instrument_is_exposed(tmp_path,monkeypatch):
    # Serializer fixture, not questionnaire wording or participant responses.
    source={'version':'test','approved_by':'test-reviewer','source':'test-only',
            'sus':{'en':['English serialization fixture']*10,'es':['Excluded serialization fixture']*10}}
    file=tmp_path/'instrument.json';file.write_text(json.dumps(source))
    monkeypatch.setattr(module,'settings',lambda:SimpleNamespace(instrument_file=str(file)))
    assert module.instruments()['sus']=={'en':source['sus']['en']}
    source['sus']={'en':source['sus']['en']}
    file.write_text(json.dumps(source))
    assert module.instruments() is not None
    source['sus']['en']=[];file.write_text(json.dumps(source))
    assert module.instruments() is None
