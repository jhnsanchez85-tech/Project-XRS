"""Isolated bridge to the deposited, unmodified v2.1 source; never a scorer substitute.

Run with the scientific Python environment. Original data stays read-only; all
operational inputs and engine-generated files live in a request-local directory.
"""
import contextlib
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

RANKING_SHA = '43148d44e283523811ee2bd76892e133353f97b5c091a05114ee91c3e160798c'
GOLD_SHA = '7e94a9b2278baea141bf424fb801dd9cac418235f0912ff186edc13c1bb9cae0'
TEXT_FIELDS = ('project_type', 'phase', 'task_description', 'risk_type', 'risk_impact',
               'risk_urgency', 'budget_flexibility', 'vendor_dependency',
               'required_competence', 'decision_maker_role', 'historical_context')
NUMBER_FIELDS = ('schedule_variance_days', 'cost_variance_pct', 'critical_path',
                 'resource_capacity', 'regulatory_constraint')
HARD = {'internal_capacity_severely_limited', 'vendor_switch_lead_time_risk',
        'avoid_high_cost_if_alternative_exists'}
SOFT = {'minimize_decision_delay', 'minimize_incremental_cost',
        'reduce_schedule_variance', 'preserve_core_scope'}


class InputInvalid(ValueError):
    pass


def applicability_ranking(scores, scenarios, actions, core):
    """Apply the deposited final candidate policy and call the original reranker."""
    merged = scores.merge(scenarios[['scenario_id', 'risk_type', 'phase']], on='scenario_id').merge(
        actions[['action_id', 'applicable_risk_types', 'applicable_phases']], on='action_id')
    applicable = merged[merged.apply(lambda a: a.risk_type in str(a.applicable_risk_types).split('|')
                                    and a.phase in str(a.applicable_phases).split('|'), axis=1)].copy()
    if applicable.empty:
        return applicable
    applicable['hcf_candidate_source'] = 'APPLICABILITY_FIRST'
    import pandas as pd
    return pd.concat([core.hcf_rerank(group, core.HCFConfig())
                      for _, group in applicable.groupby('scenario_id')], ignore_index=True)


def original_check(root):
    """Run the actual deposited harness, without editing it or its expectations."""
    with tempfile.TemporaryDirectory(prefix='pxrs-canonical-') as directory:
        copy = Path(directory) / 'release'
        shutil.copytree(root, copy, ignore=shutil.ignore_patterns('reproduced_outputs', '__pycache__'))
        # copytree preserves the protected installation's directory modes.
        # Only this disposable copy must permit the original harness to write.
        copy.chmod(0o700)
        for path in copy.rglob('*'):
            path.chmod(0o700 if path.is_dir() else 0o600)
        run = subprocess.run([sys.executable, str(copy / '04_code/reproduce_projectxrs_v2_1.py')],
                             capture_output=True, text=True, timeout=240,
                             env=dict(os.environ, MPLBACKEND='Agg', PYTHONDONTWRITEBYTECODE='1'))
        if run.returncode:
            raise RuntimeError('Deposited canonical harness failed')
        report = json.loads(run.stdout)
        if (report.get('REPRODUCIBILITY_PASSED') is not True
                or report['ranking_sha256'] != RANKING_SHA
                or report['gold_scientific_sha256'] != GOLD_SHA
                or report['Top5_rows'] != 600):
            raise RuntimeError('Canonical identity mismatch')
        # Independently compare this bridge's candidate policy + ORIGINAL reranker
        # against deposited identities and scores, never self-generated expectations.
        import pandas as pd
        import numpy as np
        sys.path.insert(0, str(copy / '04_code'))
        import projectxrs_v2_0_complete as core
        repaired = copy / 'reproduced_outputs/repaired_input'
        scores = pd.read_csv(copy / 'reproduced_outputs/base_runtime/all_runtime_scores_v0.1.csv', float_precision='round_trip')
        scenarios = pd.read_csv(repaired / 'projectxrs_scenarios_v0.2.csv')
        actions = pd.read_csv(repaired / 'projectxrs_candidate_actions_v0.2.csv')
        ranked = applicability_ranking(scores, scenarios, actions, core)
        top = ranked[ranked.hcf_rank <= 5].sort_values(['scenario_id', 'hcf_rank'])
        expected = pd.read_csv(copy / '02_data/processed/ProjectXRS_HCF_Final_v2.1_Top5_REPRODUCED.csv',
                               float_precision='round_trip').sort_values(['scenario_id', 'hcf_rank'])
        if list(zip(top.scenario_id, top.action_id)) != list(zip(expected.scenario_id, expected.action_id)):
            raise RuntimeError('Bridge canonical identity mismatch')
        error = float(np.max(np.abs(top.hcf_score.to_numpy() - expected.hcf_score.to_numpy())))
        if error > 1e-12:
            raise RuntimeError('Bridge canonical score mismatch')
        report['bridge_validation'] = {'ordered_identities': len(top), 'maximum_score_error': error,
                                       'score_tolerance': 1e-12, 'candidate_policy': 'APPLICABILITY_FIRST'}
        fidelity = pd.read_csv(copy / 'reproduced_outputs/xai/projectxrs_xai_fidelity_audit_v1.0.csv')
        if len(fidelity) != 600 or not fidelity.all_checks_pass.eq(True).all():
            raise RuntimeError('Deposited XAI fidelity mismatch')
        return report


def operational_row(payload, scenarios):
    context = payload.get('context', {})
    required = set(TEXT_FIELDS + NUMBER_FIELDS)
    missing = sorted(required - set(context))
    if missing:
        raise InputInvalid('Required engine context fields: ' + ', '.join(missing))
    if set(context) - required:
        raise InputInvalid('Unsupported engine context fields: ' + ', '.join(sorted(set(context) - required)))
    risks = payload.get('risks', [])
    if len(risks) != 1:
        raise InputInvalid('Evaluate exactly one characterized risk per engine scenario.')
    row = {key: str(context[key]) for key in TEXT_FIELDS}
    for key in ('project_type', 'phase', 'risk_type', 'risk_impact', 'risk_urgency',
                'budget_flexibility', 'vendor_dependency'):
        if row[key] not in set(scenarios[key].astype(str)):
            raise InputInvalid('Unsupported frozen vocabulary for ' + key)
    for key in NUMBER_FIELDS:
        try:
            row[key] = float(context[key])
        except (TypeError, ValueError):
            raise InputInvalid('A finite number is required for ' + key) from None
        if not math.isfinite(row[key]):
            raise InputInvalid('A finite number is required for ' + key)
    for key in ('critical_path', 'regulatory_constraint'):
        if row[key] not in (0, 1):
            raise InputInvalid(key + ' must be 0 or 1')
        row[key] = int(row[key])
    if not 0 <= row['resource_capacity'] <= 1:
        raise InputInvalid('resource_capacity must be between 0 and 1')
    constraints = payload.get('constraints', {})
    if set(constraints) - {'hard_constraints', 'soft_constraints'}:
        raise InputInvalid('Use only hard_constraints and soft_constraints with frozen constraint codes.')
    for name, allowed in [('hard_constraints', HARD), ('soft_constraints', SOFT)]:
        codes = str(constraints.get(name, 'none')).split('|')
        if any(code not in allowed | {'none'} for code in codes):
            raise InputInvalid('Unsupported frozen constraint code in ' + name)
        row[name] = '|'.join(codes)
    # The original annotation-pool audit derives a NumPy seed from identifier
    # digits. Use an alphabetic operational namespace to avoid seed overflow;
    # this does not affect HCF scoring, tie-breaking or candidate applicability.
    identifier = 'OP-' + hashlib.sha256(json.dumps(payload, sort_keys=True, allow_nan=False).encode()).hexdigest()[:24].translate(
        str.maketrans('0123456789abcdef', 'ABCDEFGHIJKLMNOP'))
    row.update(scenario_id=identifier, project_id='OPERATIONAL', task_id=identifier,
               risk_id=identifier, risk_description=risks[0]['name'],
               risk_probability=float(risks[0]['probability']), source_type='user_operational_input',
               provenance_note='User input; separate from frozen research benchmark.',
               snapshot_id='operational', name=payload.get('name', 'Operational scenario'))
    return row


def public_results(engine, sid, ranked):
    results = []
    winner = str(ranked.iloc[0].action_id) if len(ranked) else None
    for _, item in ranked.head(5).iterrows():
        aid = str(item.action_id)
        x = engine.explain_action(sid, aid)
        if not x['fidelity_contract']['all_checks_pass']:
            raise RuntimeError('Original explanation fidelity failed')
        score = x['score_explanation']
        h = x['history_evidence']
        c = x['context_evidence']
        constraints = x['constraint_evidence']
        kg = x['kg_evidence']
        # Explicit numeric/code allowlist: no expert labels, identities, rationales,
        # Gold data, raw summaries, or individual historical records cross the API.
        evidence = [
            {'kind': 'historical', 'text': json.dumps({'source_type': 'semi-synthetic development history; not empirical ground truth',
                 'matched_records': h['n'], 'fallback_level': h['fallback_level'],
                 'history_score': score['raw_features']['history']})},
            {'kind': 'contextual', 'text': json.dumps({'components': c['derived_components'],
                 'weighted_contributions': c['weighted_contributions']})},
            {'kind': 'constraint', 'text': json.dumps({'hard_feasible': constraints['hard_feasible'],
                 'violations': constraints['hard_violations'], 'soft_constraint_fit': constraints['soft_constraint_fit'],
                 'ranking_policy': 'Frozen v2.1 applicability-first; feasibility is not a lexicographic priority.'})},
        ]
        for path in kg['grounded_paths']:
            for triple in path['triples']:
                evidence.append({'kind': 'knowledge_graph', 'text': json.dumps({
                    'subject': triple['subject_uri'], 'predicate': triple['predicate_uri'],
                    'object': triple['object_uri']}), 'source_uri': triple['subject_uri']})
        contrastive = counterfactual = 'No alternative exists in the applicable candidate pool.'
        alternative = aid if aid != winner else (str(ranked.iloc[1].action_id) if len(ranked) > 1 else None)
        if alternative:
            contrast = engine.contrast(sid, winner, alternative)
            if not contrast['fidelity_pass']:
                raise RuntimeError('Original contrastive fidelity failed')
            contrastive = json.dumps({key: contrast[key] for key in (
                'preferred_action_id', 'alternative_action_id', 'score_margin',
                'contribution_deltas_preferred_minus_alternative', 'fidelity_error')})
            cf = engine.score_counterfactual(sid, winner, alternative)
            counterfactual = json.dumps({key: cf[key] for key in (
                'winner_action_id', 'alternative_action_id', 'margin_to_overcome',
                'single_feature_counterfactuals', 'interpretation_guard', 'status')})
        results.append({'id': aid, 'title': x['action']['action_description'],
                        'score': score['stored_hcf_score'], 'decomposition': score['contributions'],
                        'explanation': 'Exact additive explanation from the frozen ProjectXRS v2.1 engine. '
                        'Historical evidence is semi-synthetic development data. Scores are ranking values, not probabilities; '
                        'knowledge-graph applicability is not causal evidence. Review hard-constraint violations before acting.',
                        'evidence': evidence, 'contrastive': contrastive, 'counterfactual': counterfactual})
    return results


def operational_recommend(root, payload):
    import pandas as pd
    from rdflib import Graph, URIRef
    sys.path.insert(0, str(root / '04_code'))
    import projectxrs_v2_0_complete as core
    from projectxrs_explainability_engine_v1 import ProjectXRSExplainabilityEngine, ExplainabilityConfig
    raw = root / '01_data/raw'
    scenarios = pd.read_csv(raw / 'projectxrs_scenarios_v0.2.csv')
    row = operational_row(payload, scenarios)
    with tempfile.TemporaryDirectory(prefix='pxrs-operational-') as directory:
        work = Path(directory)
        for name in ('projectxrs_historical_decisions_raw_v0.2.csv', 'projectxrs_ontology_v0.2.owl'):
            shutil.copyfile(raw / name, work / name)
        # Use the deposited repaired action catalog/KG verbatim; never repair or
        # edit the benchmark in application execution.
        actions = pd.read_csv(root / '02_data/processed/ProjectXRS_ActionCatalog_REPAIRED_v1.1.csv')
        actions.to_csv(work / 'projectxrs_candidate_actions_v0.2.csv', index=False)
        pd.DataFrame([row], columns=scenarios.columns).to_csv(work / 'projectxrs_scenarios_v0.2.csv', index=False)
        graph = Graph().parse(root / '02_data/processed/ProjectXRS_KG_REPAIRED_v1.1.ttl', format='turtle')
        # Scenario declarations are user-supplied context, never inferred facts.
        # The new OP identifiers cannot collide with the frozen benchmark.
        pred = {str(p).rsplit('#', 1)[-1].rsplit('/', 1)[-1]: p for _, p, _ in graph}
        def original_uri(kind, value):
            return next(term for s, _, o in graph for term in (s, o)
                        if str(term).endswith('/' + kind + '/' + value))
        sid = row['scenario_id']
        s = URIRef('urn:projectxrs:operational/Scenario/' + sid)
        risk = URIRef('urn:projectxrs:operational/Risk/' + sid)
        graph.add((s, pred['hasRisk'], risk))
        graph.add((s, pred['occursInPhase'], original_uri('Phase', row['phase'])))
        graph.add((risk, pred['hasRiskCategory'], original_uri('RiskCategory', row['risk_type'])))
        graph.serialize(work / 'projectxrs_kg_v0.2.ttl', format='turtle')
        scores, *_ = core.score_all(work, work / 'generated', core.Config())
        # The final deposited v2.1 reproducer uses applicability-first over the
        # complete pool, NOT the older wrapper's dual-channel candidate union.
        ranked = applicability_ranking(scores, pd.DataFrame([row]), actions, core)
        if ranked.empty:
            return []
        engine = ProjectXRSExplainabilityEngine(core, work, scores, ranked, ranked.head(5),
                                               core.Config(), core.HCFConfig(), ExplainabilityConfig())
        return public_results(engine, sid, ranked)


if __name__ == '__main__':
    root = Path(sys.argv[1]).resolve()
    os.environ['MPLBACKEND'] = 'Agg'
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            result = original_check(root) if sys.argv[2] == 'check' else operational_recommend(root, json.load(sys.stdin))
        print(json.dumps({'result': result}, allow_nan=False))
    except InputInvalid as error:
        print(json.dumps({'input_error': str(error)[:600]}))
        sys.exit(2)
    except Exception:
        print(json.dumps({'error': 'Original scientific execution failed; no substitute result was produced.'}))
        sys.exit(1)
