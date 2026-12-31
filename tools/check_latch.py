"""Recompute the LatchBio coverage example from a saved public V1 JSON export."""
import argparse
import json
from math import isclose
from pathlib import Path

from results import shared_scores


def verify(board, source):
    """Check the selected rows against the actual components, including missing IDs."""
    if source['resultVersion'] != 'v1' or source['dataUpdatedAt'] != board['updated']:
        raise ValueError('Different LatchBio release or data date')
    check = board['coverage_check']
    included = [b for b in source['benchmarks']
                if b['assessment'] == 'capabilities' and not b['excludeFromOverall']]
    weights = {b['id']: b['overallWeightEvaluationCount'] for b in included}
    omissions = [b['id'] for b in included if b['label'] == check['excluded']]
    if len(omissions) != 1:
        raise ValueError('Expected exactly one benchmark with the excluded label')
    omitted = omissions[0]
    if (len(weights) != len(included) or any(b['weight'] != 1 for b in included)
            or sum(weights.values()) != check['total_weight'] or weights[omitted] != check['excluded_weight']):
        raise ValueError('Check component weights and eligibility')
    shared = shared_scores(board)
    if shared['count'] != len(weights) - 1:
        raise ValueError('Different number of capability benchmarks')
    selected = source['capabilitiesLeaderboard'][:len(board['rows'])]
    for row, (name, coverage, _), (_, _, adjusted) in zip(selected, board['rows'], shared['rows'], strict=True):
        label = ' · '.join(filter(None, (row['model'].removesuffix('*'), row['harness'], row['modelVariant'])))
        if label != name or row['benchmarkCoverage'] != coverage:
            raise ValueError('Check source order, configuration and coverage for '+name)
        inputs = check['inputs'][name]
        scores = row['scores']
        missing = {key for key in weights if scores.get(key) is None}
        if missing != set(row['missingBenchmarks']) or missing - {omitted}:
            raise ValueError('Different missing benchmarks for '+name)
        if inputs != dict(overall=row['overallScorePct'], excluded_score=scores.get(omitted)):
            raise ValueError('Coverage inputs changed for '+name)
        observed = [key for key in weights if key not in missing]
        common = [key for key in weights if key != omitted]
        overall = sum(scores[k]*weights[k] for k in observed) / sum(weights[k] for k in observed)
        matched = sum(scores[k]*weights[k] for k in common) / sum(weights[k] for k in common)
        if not isclose(overall, inputs['overall']) or f'{matched:.1f}%' != adjusted:
            raise ValueError('Component scores do not reproduce the comparison for '+name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('export', type=Path)
    source = json.loads(parser.parse_args().export.read_text())
    fieldwork = json.loads((Path(__file__).resolve().parents[1]/'data/fieldwork.json').read_text())
    board = next(b for b in fieldwork['boards'] if b['id'] == 'biology')
    verify(board, source)
    print(f"Verified the published and shared scores for {len(board['rows'])} configurations on {board['updated']}.")
