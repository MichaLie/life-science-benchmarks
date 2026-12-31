"""Check the evidence review attached to each version of a local record."""
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
import re
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parent
REVIEWS = ROOT / 'audit/reviews'
BASELINE = ROOT / 'audit/baseline.json'
CHECKS = ('identity_and_version', 'sources_and_corrections', 'claims_and_limits',
          'access_and_rights', 'metadata_and_links', 'dependent_pages')
ROLES = ('AI editorial', 'Human editorial', 'Independent domain review')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, 'Repeated JSON key: '+key)
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_pairs)


def fingerprint(value):
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def inventory(c, fw, specs, templates, vocabulary=None):
    """Include upstream content in the digest of each dependent project and pair."""
    result = {}
    def add(key, content, source, depends=(), identifier=None):
        require(key not in result, 'Duplicate record '+key)
        inputs = {k:result[k]['sha256'] for k in depends}
        result[key] = dict(sha256=fingerprint([content, inputs]), source=source, identifier=identifier)
    if vocabulary is not None:
        description = {k:v for k,v in c.items() if k not in ('records','comparisons','modified','version')}
        add('catalogue/description',description,'data/catalog.json',identifier=c['identifier'])
    for r in c['records']:
        add('reading/'+r['slug'], r, r['sources'][0]['url'], identifier=r['identifier'])
    for t in fw['access']:
        add('route/'+t['id'], t, t['links'][0][1], identifier=t['identifier'])
    for b in fw['boards']:
        add('board/'+b['id'], b, b['source'], identifier=b['identifier'])
    for topic in fw['frontier']:
        add('frontier/'+topic['id'], topic, topic['reports'][0]['source'], identifier=topic['identifier'])
    add('models/open-weights',fw['open_weights'],'data/fieldwork.json')
    for pair in c['comparisons']:
        deps = ['reading/'+side['record'] for side in pair['sides']]
        add('pair/'+pair['slug'], pair, 'data/catalog.json', deps)
    for spec in specs:
        deps = ['reading/'+s for s in spec.get('editions',[])]
        deps += ['route/'+s for s in spec.get('tests',[])]
        deps += ['route/'+s for s in spec.get('related_tests',[])]
        if spec.get('board'):
            deps.append('board/'+spec['board'])
        require(deps, 'No members in '+spec['slug'])
        add('project/'+spec['slug'], spec, 'data/projects.json', deps)
    for path in sorted(templates.glob('*.html')):
        # The graph and interpretation rely on the same three Vals boards and model identities.
        deps = (['frontier/terminal-science','board/investigation','board/science','models/open-weights']
                if path.stem=='frontier' else [])
        add('page/'+path.stem, path.read_text(), 'templates/'+path.name, deps)
    if vocabulary is not None:
        add('vocabulary/edam', vocabulary, vocabulary['source'])
    return result


def meaningful(value):
    return (isinstance(value,str) and len(value.strip()) >= 3 and
            not re.fullmatch(r'(?i)(?:todo|tbd|pending|unknown|n/a|none|placeholder|\.{3}|<.*>)', value.strip()))


def review(history, form, modified, version):
    """Append one completed review. An unresolved check never advances the ledger."""
    fields = {'version','date','author','reviewer','role','checks','scope','limitations','records','decision'}
    require(set(form)==fields, 'Review fields differ from the pending form')
    require(form['decision']=='accepted', 'Unresolved audit decision')
    require(form['role'] in ROLES, 'Unrecognised reviewer role')
    require(date.fromisoformat(form['date']) <= date.fromisoformat(modified), 'Review postdates dataset')
    require(semver(form['version'])<=semver(version), 'Review has a future version')
    require(all(meaningful(form[k]) for k in ('author','reviewer','scope','limitations')), 'Incomplete review attribution or scope')
    if form['role']=='Independent domain review':
        require(form['reviewer'].strip().casefold()!=form['author'].strip().casefold(), 'Author cannot sign an independent review')
    require(isinstance(form['checks'],dict) and set(form['checks'])==set(CHECKS) and
            all(meaningful(v) for v in form['checks'].values()), 'Document all six checks')
    require(isinstance(form['records'],dict) and form['records'], 'Empty audit')
    for key, item in form['records'].items():
        require(set(item)=={'sha256','source','identifier','locator'}, 'Unexpected review fields for '+key)
        require(re.fullmatch('[a-f0-9]{64}',item['sha256']) and meaningful(item['source']) and
                meaningful(item['locator']), 'Missing fingerprint, source or locator for '+key)
        previous = history.get(key)
        if previous:
            require(previous['identifier']==item['identifier'], 'Record identifier changed for '+key)
            require(previous.get('date','')<=form['date'], 'Out-of-order reviews for '+key)
            require(semver(previous.get('version','0.0.0'))<=semver(form['version']), 'Review version regressed for '+key)
        history[key] = {**item, 'date':form['date'], 'role':form['role'], 'version':form['version']}


def semver(value):
    require(re.fullmatch(r'\d+\.\d+\.\d+', value), 'Expected a three-part version')
    return tuple(map(int,value.split('.')))


def outstanding(current, history, catalog):
    removed = sorted(set(history)-set(current))
    require(not removed, 'Retain the cited identity and document retirement instead of deletion: '+', '.join(removed))
    pending = {}
    for key, item in current.items():
        prev = history.get(key,{})
        if prev:
            require(prev['identifier']==item['identifier'], 'UUID drift: '+key)
        if any(prev.get(k)!=v for k,v in item.items()):
            pending[key] = {**item, 'locator':''}
    for r in catalog['records']:
        key = 'reading/'+r['slug']
        if key not in pending and r['review']=='Domain reviewed':
            require(history[key].get('role')=='Independent domain review','Missing domain review for '+key)
        if key not in pending and 'date' in history[key]:
            require(history[key]['date']>=r['reviewed'], 'Audit predates editorial check for '+key)
    return pending


def check(c,fw,specs,vocabulary,report=False):
    base = read(BASELINE)
    require(fingerprint(base)==BASELINE_SHA256, 'The frozen editorial baseline was changed')
    require(base['catalogue']==c['identifier'], 'Catalogue identity changed')
    current = inventory(c,fw,specs,ROOT/'templates',vocabulary)
    history = base['records']
    for path in sorted(REVIEWS.glob('*.json')):
        try:
            form = read(path)
            require(re.fullmatch(r'\d{4}-\d{2}-\d{2}-\d{2}\.json',path.name)
                    and path.name[:10]==form['date'], 'Use the actual review date in YYYY-MM-DD-NN.json')
            require(not re.search(r'(?i)file://|/users/[^/]+/|/home/[^/]+/|/fulltext/|/downloads/|life-science-benchmark-research',
                                  json.dumps(form)), 'Use public sources and repository paths in reviews')
            review(history,form,c['modified'],c['version'])
        except (ValueError,TypeError,KeyError) as err:
            raise ValueError(f'{path.name}: {err}') from err
    pending = outstanding(current, history, c)
    for kind,records in [('route',fw['access']),('board',fw['boards']),('frontier',fw['frontier'])]:
        for record in records:
            key=kind+'/'+record['id']
            if key not in pending and 'date' in history[key]:
                require(history[key]['date']>=record['checked'], 'Audit predates source check for '+key)
    if report:
        return pending
    require(not pending, 'Unreviewed or changed content: '+', '.join(pending)+'. Run python3 audit.py --pending')
    return history


def check_tracked_paths(names):
    """Keep local evidence and environment files out of the Git index, even after git add -f."""
    for name in names:
        path = Path(name.lower())
        private = (set(path.parts) & {'fulltext', 'life-science-benchmark-research', 'private'}
                   or path.name.endswith('.env') or path.name.startswith('.env.')
                   or (path.suffix == '.pdf' and name != 'workshop/paired-readings.pdf'))
        require(not private, 'Keep private evidence and environment files outside Git: '+name)


def compare_base(ref, c):
    """Protect already reviewed history on a pull request, including the first reviewed version."""
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=ROOT)
    commit = git('rev-parse','--verify','--end-of-options',ref+'^{commit}').decode().strip()
    require(re.fullmatch('[a-f0-9]{40,64}',commit), 'Invalid base commit')
    def old(path):
        return git('show',commit+':'+path)
    paths = git('ls-tree','-r','--name-only',commit,'audit').decode().splitlines()
    for path in paths:
        require((ROOT/path).is_file() and old(path)==(ROOT/path).read_bytes(), 'Audit history must be append-only: '+path)
    prior = json.loads(old('data/catalog.json'))
    require(c['modified']>=prior['modified'] and semver(c['version'])>=semver(prior['version']), 'Version or date went backwards')
    changed = any(old('data/'+p)!=(ROOT/'data'/p).read_bytes() for p in ('catalog.json','projects.json','fieldwork.json'))
    if changed:
        require(semver(c['version'])>semver(prior['version']), 'Change the version for a data update')
    prior_readings={r['slug']:r for r in prior['records']}
    for r in c['records']:
        previous=prior_readings.get(r['slug'])
        if previous and previous!=r:
            notes=previous['changes']
            require(r['changes'][:len(notes)]==notes and len(r['changes'])>len(notes),
                    'Append a dated change note for '+r['slug'])
            require(r['reviewed']>=previous['reviewed'], 'Review date went backwards: '+r['slug'])
    prior_fw=json.loads(old('data/fieldwork.json'))
    for field in ('boards','access','frontier'):
        checked={r['id']:r['checked'] for r in prior_fw.get(field,[])}
        for r in read(ROOT/'data/fieldwork.json')[field]:
            require(r['checked']>=checked.get(r['id'],''), 'Source check date went backwards: '+r['id'])
    for row in json.loads(old('docs/index.json'))['projects']:
        expected=uuid.uuid5(uuid.UUID(c['identifier']), 'index/'+row['slug']).urn
        require(row['identifier']==expected, 'Keep the earlier project UUID for '+row['slug'])
    previous = {s['slug']:s['since'] for s in json.loads(old('data/projects.json'))}
    for s in read(ROOT/'data/projects.json'):
        if s['slug'] in previous:
            require(s['since']==previous[s['slug']], 'First index version changed: '+s['slug'])
        else:
            require(semver(prior['version'])<semver(s['since'])<=semver(c['version']), 'Invalid first version: '+s['slug'])
    for r in REVIEWS.glob('*.json'):
        if r.relative_to(ROOT).as_posix() not in paths:
            require(semver(read(r)['version'])>semver(prior['version']), 'Do not backdate an audit against the base version')
    if 'data/edam.json' in git('ls-tree','--name-only',commit,'data/edam.json').decode():
        old_vocab=json.loads(old('data/edam.json'))
        new_vocab=read(ROOT/'data/edam.json')
        if new_vocab!=old_vocab:
            require(semver(c['version'])>semver(prior['version']), 'Change the version for a vocabulary update')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pending',action='store_true',help='Print an unsigned form for records needing review')
    parser.add_argument('--base',help='Also protect the previous Git revision and its review history')
    args=parser.parse_args()
    c,fw,specs,vocabulary=[read(ROOT/'data'/f) for f in ('catalog.json','fieldwork.json','projects.json','edam.json')]
    rows=check(c,fw,specs,vocabulary,report=args.pending)
    if args.pending:
        print(json.dumps(dict(version=c['version'],date='',author='',reviewer='',role='',decision='pending',
                              scope='',limitations='',checks={k:'' for k in CHECKS},records=rows),
                         ensure_ascii=False,indent=2))
    else:
        if (ROOT/'.git').exists():
            names=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT)
            check_tracked_paths(names.decode('utf-8',errors='replace').split('\0'))
        if args.base:
            compare_base(args.base,c)
        print(f'{len(rows)} inputs accounted for. No unreviewed changes. Scientific accuracy still requires source review.')


BASELINE_SHA256 = '215429196a6094d69eacf0b500c3f46bd7a7fa579e0b0e2357f2cc7615e40552'
if __name__=='__main__':
    try:
        main()
    except (ValueError,KeyError,TypeError) as exc:
        sys.exit(f'Audit failed: {exc}')
