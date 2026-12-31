"""Derive comparisons from reviewed snapshots, offline."""
import re
from decimal import Decimal


def report_stats(report):
    """Compare only the rows of one report, at its published precision."""
    names, values = zip(*report['rows'])
    scores = [Decimal(x) for x in values if x is not None]
    if len(set(names)) != len(names) or len(scores) < 2:
        raise ValueError('Need distinct configurations and at least two scores')
    if None in values[:len(scores)] or scores != sorted(scores, reverse=True):
        raise ValueError('Sort scores high to low, with missing scores last')
    if report['unit'] == '%' and (scores[0] > 100 or
                                  (scores[-1] < 0 and report['metric'] != 'Raw score')):
        raise ValueError('Invalid percentage')
    gap = scores[0] - scores[1]
    stats = dict(leaders=scores.count(scores[0]), gap=gap)
    if 'leader_se' in report:
        error = Decimal(report['leader_se'])
        if report['unit'] != '%' or not 0 < gap < error <= 100:
            raise ValueError('Revisit the illustration of the reported standard error')
        stats['relative'] = gap * 100 / error
    return stats


def model_chart(fw):
    """Align the same named models, never the positions, across three Vals tables."""
    boards = {b['id']:b for b in fw['boards']}
    terminal = next(t for t in fw['frontier'] if t['id']=='terminal-science')
    vals = next(r for r in terminal['reports'] if r['publisher']=='Vals AI')
    if vals['kind']!='Board' or vals['unit']!='%' or len(vals['source_rows'])!=len(vals['rows']):
        raise ValueError('Check the Vals AI science report, units and source positions')
    tests = [
        ('investigation','BioMysteryBench',boards['investigation']),
        ('terminal-science','Terminal-Bench-Science',dict(
            updated=vals['published'], checked=terminal['checked'], source=vals['source'],
            rows=[[name,pos,score+'%'] for (name,score),pos in zip(vals['rows'],vals['source_rows'])])),
        ('science','Science Index',boards['science'])
    ]
    if not vals['published'] or len({b['updated'] for _,_,b in tests})!=1:
        raise ValueError('Use the same published date for the three Vals AI comparisons')
    # Include the leading three on each board (and ties), a Gemini reference
    # and the publicly documented open-weight checkpoints selected for the chart.
    selected = {'Gemini 4 Neon',*fw['open_weights']}
    charts = []
    for key,label,source in tests:
        entries = []
        seen = set()
        for name,position,*_,raw in source['rows']:
            if name in seen or not re.fullmatch(r'\d+\.\d{2}%',raw):
                raise ValueError('Expected unique model names and two-place percentages for '+key)
            score=Decimal(raw[:-1])
            if not 0<=score<=100 or (entries and
                    (int(position)<=entries[-1]['position'] or score>entries[-1]['score'])):
                raise ValueError('Check source order and scores on '+key)
            entries.append(dict(name=name,position=int(position),score=score))
            seen.add(name)
        if [r['position'] for r in entries[:3]]!=[1,2,3]:
            raise ValueError('Include all of the first three source rows for '+key)
        selected.update(r['name'] for r in entries if r['score']>=entries[2]['score'])
        charts.append(dict(id=key,label=label,updated=source['updated'],checked=source['checked'],
                           source=source['source'],rows=entries))
    for chart in charts:
        chart['rows']=[r for r in chart['rows'] if r['name'] in selected]
        if len(chart['rows'])!=len(selected):
            raise ValueError('Missing a selected configuration on '+chart['id'])
    return charts


def shared_scores(board):
    """Remove one component only where it was included in the weighted mean."""
    check = board['coverage_check']
    inputs = check['inputs']
    names = [row[0] for row in board['rows']]
    if len(names) != len(inputs) or set(names) != set(inputs):
        raise ValueError('Match coverage inputs to each configuration exactly once')
    total, removed = check['total_weight'], check['excluded_weight']
    if not 0 < removed < total:
        raise ValueError('Invalid weight for the omitted benchmark')
    if {r['excluded_score'] is None for r in inputs.values()} != {True, False}:
        raise ValueError('The comparison needs both complete and partial coverage')

    rows = []
    count = None
    for name, coverage, shown in board['rows']:
        overall = Decimal(str(inputs[name]['overall']))
        component = inputs[name]['excluded_score']
        if f'{overall:.1f}%' != shown:
            raise ValueError('Published score differs from coverage inputs for '+name)
        used, possible = map(int, coverage.split('/'))
        if count is None:
            count = possible - 1
        expected = count if component is None else possible
        if count < 1 or possible != count + 1 or used != expected:
            raise ValueError('Inconsistent coverage for '+name)
        adjusted = overall if component is None else (
            overall * total - Decimal(str(component)) * removed
        ) / (total - removed)
        if not 0 <= adjusted <= 100:
            raise ValueError('Invalid shared score for '+name)
        rows.append([name, shown, f'{adjusted:.1f}%'])
    return dict(count=count, rows=rows, weight=total-removed)


def vals_pair(science, biology):
    """Only show a reversal with two distinct, unambiguous leaders on the same date."""
    if not science['updated'] or science['updated'] != biology['updated']:
        return []
    scores = []
    for board in (science, biology):
        values = {}
        for name, *_, score in board['rows']:
            if name in values or not re.fullmatch(r'\d+(?:\.\d+)?%', score):
                raise ValueError('Expected a unique model and percentage on '+board['id'])
            values[name] = score
        numbers = [Decimal(value[:-1]) for value in values.values()]
        if max(numbers) > 100 or numbers != sorted(numbers, reverse=True):
            raise ValueError('Check percentages and source order on '+board['id'])
        if numbers.count(numbers[0]) != 1:
            return []
        scores.append(values)
    leaders = [next(iter(values)) for values in scores]
    if leaders[0] == leaders[1] or any(name not in values for name in leaders for values in scores):
        return []
    return [[name, scores[0][name], scores[1][name]] for name in leaders]
