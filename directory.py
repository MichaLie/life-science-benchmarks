"""Join the curated records without inferring identity from similar names or related links."""
from collections import Counter
import re
import uuid

LENSES = {'':'All', 'compare':'With results', 'test':'Testing info',
          'guides':'Worked guides', 'use':'Documented reuse', 'recent':'Recently added'}
SCORABLE = {'Self-score', 'Subset', 'Submit'}
EDAM = 'http://edamontology.org/'
FIELDS = ['identifier','slug','name','domain','stage','question','design','uptake','report_years','edition_note',
          'result_kind','result_url','access','gates','tools','route_labels','test_urls','formats','reading_urls',
          'edam_uris','edam_labels','edam_note','edam_version',
          'sources','record','editions','tests','board','member_ids','since','version','rights','license','task']


def comparison(spec, editions, tests):
    """Select a shortcut to results. Keep board snapshots separate from provider claims."""
    kind = spec.get('comparison')
    if 'board' in spec:
        return 'Snapshot', 'results.html#' + spec['board']
    if kind == 'providers':
        return 'Provider', 'results.html#provider-' + tests[0]['id']
    if kind == 'proteins':
        return 'Worked table', 'results.html#proteins'
    if kind in ('board', 'report'):
        return ('Board' if kind == 'board' else 'Provider'), editions[0]['sources'][0]['url']
    for key, label in [('board_link','Board'), ('study_link','Study')]:
        if key in spec:
            return label, dict(tests[0]['links'])[spec[key]]
    if any('guide' in r for r in editions):
        guide = next(r for r in editions if 'guide' in r)
        return 'Worked table', 'benchmarks/' + guide['slug'] + '.html#comparison'
    return '', ''


def mapping(spec, editions, vocabulary):
    labels = vocabulary['topics']
    if sum(k in spec for k in ('editions','topic','unmapped')) != 1:
        raise ValueError(f"{spec['slug']} needs a reading, EDAM topic or reason for no mapping")
    uris = list(dict.fromkeys(r['edam']['uri'] for r in editions))
    if 'topic' in spec:
        uris.append(EDAM+spec['topic'])
    note = spec.get('unmapped','')
    if not uris and len(note.strip())<20:
        raise ValueError(f"Explain why {spec['slug']} has no EDAM topic")
    for uri in uris:
        if not uri.startswith(EDAM) or uri[len(EDAM):] not in labels:
            raise ValueError(f"Unverified EDAM topic {uri}")
    for r in editions:
        if r['edam']['label'] != labels[r['edam']['uri'][len(EDAM):]]:
            raise ValueError(f"EDAM label mismatch for {r['slug']}")
    return uris, [labels[u[len(EDAM):]] for u in uris], note


def projects(specs, catalog, records, routes, boards, base, use, vocabulary):
    # A new or duplicated source record must trigger a decision about where it belongs.
    for field, pool in [('editions',records), ('tests',routes), ('board',boards)]:
        if field == 'board':
            counts = Counter(s['board'] for s in specs if 'board' in s)
        else:
            counts = Counter(key for s in specs for key in s.get(field, []))
        assert counts == Counter(pool.keys()), (field, counts - Counter(pool.keys()), set(pool)-set(counts))
    assert len({s['slug'] for s in specs}) == len(specs)
    namespace = uuid.UUID(catalog['identifier'])
    def path(url):
        return url if not url or url.startswith('https://') else base + url
    def version(v):
        assert re.fullmatch(r'\d+\.\d+\.\d+',v)
        return tuple(map(int,v.split('.')))
    latest_addition = max((s['since'] for s in specs), key=version)
    for s in specs:
        slug = s['slug']
        assert re.fullmatch('[a-z0-9-]+', slug) and version(s['since']) <= version(catalog['version'])
        assert set(s) <= {'slug','name','task','since','editions','tests','board','domain','stage','design',
                          'comparison','board_link','study_link','edition_note','route_labels',
                          'related_tests','topic','unmapped'}, slug
        assert sum(k in s for k in ('board','board_link','study_link','comparison')) <= 1, slug
        assert s.get('comparison') in (None,'board','report','proteins','providers')
        editions = [records[k] for k in s.get('editions', [])]
        tests = [routes[k] for k in s.get('tests', [])]
        snapshots = [boards[s['board']]] if 'board' in s else []
        members = editions + tests + snapshots
        first = members[0]
        uris, labels, note = mapping(s, editions, vocabulary)
        route_labels=s.get('route_labels',{})
        if route_labels or len(tests)>1:
            assert set(route_labels)==set(s['tests']), 'Label every distinct route for '+slug
        for key in s.get('related_tests',[]):
            assert key not in s.get('tests',[]) and routes[key].get('guide') in s['editions'] and s.get('edition_note'), slug
        if snapshots and tests:
            assert snapshots[0]['route'] in s['tests'], 'Board points outside the project: '+slug
        if editions:
            domain, stage, design = (first[k] for k in ['domain','stage','design'])
        else:
            domain = s['domain']
            stage = s.get('stage', 'Model evaluation' if first.get('tool') == 'Model' else 'Agent evaluation')
            design = s.get('design','Benchmark')
        uptake = min([r['uptake'] for r in editions] or [use[-1]], key=use.index)
        result_kind, url = comparison(s, editions, tests)
        formats = [r['format'] for r in editions]
        access = [t['access'] for t in tests]
        years = [r['report_year'] for r in editions if r['report_year']]
        sources = [r['sources'][0]['url'] for r in editions] + [t['links'][0][1] for t in tests] + [b['source'] for b in snapshots]
        flags = {'compare':bool(url), 'test':bool(tests), 'guides':'Guide' in formats,
                 'use':uptake != use[-1], 'recent':s['since']==latest_addition}
        yield dict(identifier=uuid.uuid5(namespace, 'index/'+slug).urn, slug=slug,
                   name=s.get('name',first['name']), task=s['task'], question=first['question'], domain=domain, stage=stage, design=design,
                   uptake=uptake, since=s['since'], report_years=years, formats=formats, access=access, gates=[t["gate"] for t in tests],
                   tools=[t['tool'] for t in tests], edition_note=s.get('edition_note',''),
                   route_labels=[route_labels.get(t['id'],{'Index':'Collection','Subset':'Try a subset',
                       'Request':'Request access'}.get(t['access'],t['access'])) for t in tests],
                   result_kind=result_kind, result_url=path(url), record=path('index.html#item-'+slug),
                   editions=s.get('editions',[]), tests=s.get('tests',[]), board=s.get('board',''),
                   reading_urls=[path('benchmarks/'+r['slug']+'.html') for r in editions],
                   test_urls=[path('test.html#'+t['id']) for t in tests],
                   edam_uris=uris, edam_labels=labels, edam_note=note, edam_version=vocabulary['version'],
                   member_ids=[r['identifier'] for r in members], sources=list(dict.fromkeys(sources)),
                   lenses=[k for k in LENSES if not k or flags[k]], scorable=bool(SCORABLE.intersection(access)))


def flatten(project, catalog):
    """Multi-value fields use the same separator in both CSV downloads."""
    row = {**catalog, **project}
    return {key:' | '.join(map(str,row[key])) if isinstance(row[key],list) else row[key] for key in FIELDS}
