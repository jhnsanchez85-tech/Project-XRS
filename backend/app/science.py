"""Fail-closed integration boundary. This is NOT the ProjectXRS algorithm.

The original source and its real API are not available in this checkout. A reviewed
adapter must implement the contract documented in docs/reproducibility.md.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from .config import settings


class ScienceUnavailable(Exception):
    pass


class Evidence(BaseModel):
    model_config = ConfigDict(extra='forbid')
    kind: Literal['historical', 'contextual', 'constraint', 'knowledge_graph']
    text: str = Field(max_length=4000)
    source_uri: str | None = Field(default=None, max_length=1000)


class Recommendation(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    id: str
    title: str
    score: float
    decomposition: dict[str, float]
    explanation: str
    evidence: list[Evidence]
    contrastive: str
    counterfactual: str


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


class FrozenEngine:
    def __init__(self):
        self.adapter = None
        self.fingerprint = None
        self.manifest = None
        self.root = None
        self.reason = 'Frozen ProjectXRS v2.1 engine and canonical artifacts have not been installed.'

    def load(self):
        cfg = settings()
        root = Path(cfg.artifact_directory).resolve()
        try:
            manifest_path = root / 'manifest.json'
            raw = manifest_path.read_bytes()
            if not cfg.artifact_manifest_sha256 or hashlib.sha256(raw).hexdigest() != cfg.artifact_manifest_sha256:
                raise ValueError('Manifest trust pin missing or mismatched')
            manifest = json.loads(raw)
            if manifest['version'] != '2.1':
                raise ValueError('Wrong engine version')
            for required in ('adapter.py', 'canonical.json', 'ranking.json', 'gold-standard.json'):
                if required not in manifest['files']:
                    raise ValueError('Required artifact missing')
            for name, sha in manifest['files'].items():
                file = (root / name).resolve()
                if not file.is_relative_to(root) or hashlib.sha256(file.read_bytes()).hexdigest() != sha:
                    raise ValueError('Artifact integrity failure')
            spec = importlib.util.spec_from_file_location('frozen_projectxrs_adapter', root / 'adapter.py')
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            adapter = module.load(root)
            canonical = json.loads((root / 'canonical.json').read_text(encoding='utf-8'))
            if not canonical:
                raise ValueError('Canonical cases missing')
            for case in canonical:
                actual = self.validate(adapter.recommend(case['input']))
                if actual != case['expected_public_output']:
                    raise ValueError('Canonical recommendation fidelity mismatch')
            self.adapter = adapter
            self.fingerprint = cfg.artifact_manifest_sha256
            self.manifest = manifest
            self.root = root
            self.reason = ''
        except Exception:
            # Do not expose paths, annotations, or engine diagnostics to API clients.
            self.adapter = None
            self.fingerprint = None
            self.manifest = None
            self.root = None
            self.reason = 'Frozen v2.1 integration is unavailable or failed integrity/canonical validation.'

    @staticmethod
    def validate(value):
        results = [Recommendation.model_validate(item).model_dump() for item in value]
        if len(results) > 5 or len({r['id'] for r in results}) != len(results):
            raise ValueError('At most five distinct recommendations are permitted')
        return results

    def recommend(self, scenario):
        if self.adapter is None:
            raise ScienceUnavailable(self.reason)
        # No re-ranking, normalization, weights, or synthetic fallbacks here.
        try:
            return self.validate(self.adapter.recommend(scenario))
        except Exception:
            raise ScienceUnavailable('Frozen engine could not produce a validated result') from None

    def verified_artifact(self,name):
        if self.adapter is None or self.manifest is None or name not in self.manifest['files']:
            raise ScienceUnavailable('Required frozen study artifact has not been verified')
        path=(self.root/name).resolve()
        if not path.is_relative_to(self.root) or hashlib.sha256(path.read_bytes()).hexdigest()!=self.manifest['files'][name]:
            raise ScienceUnavailable('Frozen study artifact integrity check failed')
        return json.loads(path.read_text(encoding='utf-8'))


def present(results, condition):
    if condition not in ('A', 'B', 'C'):
        raise ValueError('Unknown condition')
    fields = ['id', 'title']
    if condition in ('B', 'C'):
        fields += ['score', 'decomposition']
    if condition == 'C':
        fields += ['explanation', 'evidence', 'contrastive', 'counterfactual']
    return [{key: item[key] for key in fields} for item in results]


frozen = FrozenEngine()
