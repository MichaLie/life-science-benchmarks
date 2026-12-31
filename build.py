"""Build the guide from the public-facing catalogue."""
from __future__ import annotations
import audit
import directory
import results
import argparse, csv, hashlib, json, math, random, shutil, uuid
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from jsonschema import Draft202012Validator, FormatChecker

# Several structural invariants below use assertions. Never run a partial check.
if not __debug__:
    raise RuntimeError('Run the build without -O or PYTHONOPTIMIZE so that all validation is active.')

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
OUT = ROOT / 'docs'
PROFILE = 'https://bioschemas.org/profiles/Dataset/1.0-RELEASE'
SCHEMA = 'https://schema.org/'
DCAT = 'http://www.w3.org/ns/dcat#'
DCT = 'http://purl.org/dc/terms/'
PROV = 'http://www.w3.org/ns/prov#'
TRAINING='https://bioschemas.org/profiles/TrainingMaterial/1.0-RELEASE'
USE=['Multiple reuse studies','Reuse documented','Uptake unassessed']
COLUMNS = ['identifier','name','edition','report_year','reference_year','event','source_type','format','domain','edam_uri','stage','question','finding','limit','check','design','design_note','uptake','basis','reviewed','review','source','source_locator','record','version','rights','license']
SOURCE_COLUMNS=['identifier','name','edition','role','title','url','locator','year','component','author_overlap','version']
# URI strings for simple consumers, explicitly typed as links for RDF processors.
CONTEXT=[SCHEMA, {key:{'@id': SCHEMA+key,'@type':'@id'} for key in ('url','contentUrl')}]
ROUTE = ['cellbench','scib','virtual-cell-2026','scbench-long']

def dump(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2)+'\n'

def art():
    """A fixed schematic of 990 common and 10 rare cells for the accuracy example."""
    rand=random.Random(18)
    points=[]
    for cx,cy,sx,sy,rot,n,color in [(94,110,33,12,-.54,270,'#12677b'),
            (171,63,38,12,.28,281,'#398097'),(214,127,36,12,.37,218,'#48898e'),
            (306,92,25,16,-.70,221,'#205777')]:
        for _ in range(n):
            x=max(-2.2,min(2.2,rand.gauss(0,1)))*sx
            y=max(-2.1,min(2.1,rand.gauss(0,1)))*sy+.009*(x*x-sx*sx)
            u=cx+x*math.cos(rot)-y*math.sin(rot)
            v=cy+x*math.sin(rot)+y*math.cos(rot)
            points.append(f'<circle cx="{u:.1f}" cy="{v:.1f}" r="{rand.uniform(1,2.4):.1f}" opacity="{rand.uniform(.43,.97):.2f}" fill="{color}"/>')
    for x,y in [(366,35),(373,44),(374,33),(382,35),(385,26),(374,24),(366,27),(390,34),(380,42),(388,40)]:
        points.append(f'<circle cx="{x}" cy="{y}" r="2.7" fill="#bb501e"/>')
    note='<ellipse cx="378" cy="34" rx="25" ry="22" stroke="#9c3d12" fill="none"/><path d="M353 28H317" stroke="#9c3d12"/><text x="311" y="32" fill="#9c3d12" text-anchor="end" font-family="Aptos,Arial,sans-serif" font-size="14" font-weight="600">10 rare cells</text>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 425 178"><g>{"".join(points)}</g>{note}</svg>'

def validate(c):
    schema=json.loads((DATA/'catalog.schema.json').read_text())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema,format_checker=FormatChecker()).validate(c)
    rows=c['records']
    assert len({r['identifier'] for r in rows}|{c['identifier']})==len(rows)+1
    assert len({r['slug'] for r in rows})==len(rows)
    assert set(ROUTE)<=set(r['slug'] for r in rows if r.get('guide'))
    pairs=c['comparisons']
    lookup={r['slug']:r for r in rows}
    slugs=set(lookup)
    assert len({p['slug'] for p in pairs})==len(pairs)
    for pair in pairs:
        both={side['record'] for side in pair['sides']}
        assert len(both)==2 and both<=slugs, pair['slug']
        for side in pair['sides']:
            if 'methods_link' in side:
                sources=lookup[side['record']]['sources']
                assert sum(s['role']=='Scoring methods' for s in sources)==1, side['record']
    for r in rows:
        uuid.UUID(r['identifier'])
        assert r['reviewed']<=c['modified'] and r['changes'][-1]['date']<=r['reviewed']
        assert r['sources'][0]['role']=='Primary comparison',r['slug']
        assert len({s['url'] for s in r['sources']})==len(r['sources']),r['slug']
        assert [x['date'] for x in r['changes']]==sorted(x['date'] for x in r['changes']),r['slug']
        reuse=len({s['url'] for s in r['sources'] if s['role']=='Reuse example'})
        assert r['uptake']==USE[2-min(2,reuse)],r['slug']
        assert (r['format']=='Guide')==('guide'in r)
        if 'guide' in r:
            tb=r['guide']['table']
            assert all(len(rr)==len(tb['columns']) for rr in tb['rows'])
        assert bool(r['report_year'])==(r['event']!='Live page')
        assert bool(r['reference_year'])==(r['event']=='Live page')
        assert (r['report_year'] or r['reference_year'])<=int(c['modified'][:4])
        for s in r['sources']:
            assert s.get('year',0)<=int(c['modified'][:4])
            assert urlparse(s['url']).netloc and urlparse(s['url']).scheme=='https'

ACCESS={'Self-score':'Score it yourself','Subset':'Try a subset','Submit':'Submit for scoring',
        'Examples':'Inspect examples','Request':'Request access','Index':'Explore a collection'}

def validate_fieldwork(c,fw):
    schema=json.loads((DATA/'fieldwork.schema.json').read_text())
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema,format_checker=FormatChecker()).validate(fw)
    assert c['identifier']==fw['catalogue']
    assert all(c[k]==fw[k] for k in ('version','modified','rights','license'))
    items=fw['boards']+fw['access']+fw['frontier']
    ids={c['identifier'],*(r['identifier'] for r in c['records'])}
    assert len({r['id'] for r in items})==len(items)
    for r in items:
        for label,url in r.get('links',r.get('evidence',[])):
            assert label.strip() and urlparse(url).scheme=='https' and urlparse(url).hostname, r['id']
        if 'links' in r:
            assert len({name for name,_ in r['links']})==len(r['links']), 'Ambiguous source label '+r['id']
        uuid.UUID(r['identifier'])
        assert r['identifier'] not in ids
        ids.add(r['identifier'])
        assert r['checked']<=c['modified']
        if 'guide' in r: assert r['guide'] in {a['slug'] for a in c['records']}
    for topic in fw['frontier']:
        reports=topic['reports']
        assert len({r['source'] for r in reports})==len(reports)
        assert reports[0]['kind']=='Release'
        for r in reports:
            assert r['kind']=='Board' or r['published']
            assert not r['published'] or r['published']<=topic['checked']
            assert all(urlparse(url).hostname for url in [r['source'],*[u for _,u in r['evidence']]])
            results.report_stats(r)
    for b in fw['boards']:
        assert urlparse(b['source']).scheme=='https' and urlparse(b['source']).hostname
        assert len(set(b['columns']))==len(b['columns']), 'Duplicate table headings'
        assert b['route'] in {a['id'] for a in fw['access']}
        assert not b['updated'] or b['updated']<=b['checked']
        assert all(len(row)==len(b['columns']) for row in b['rows'])
        if 'coverage_check' in b:
            assert b['id']=='biology' and b['columns'][1:]==['Coverage','Score']
            results.shared_scores(b)
    return results.model_chart(fw)

def validate_index(index):
    schema=audit.read(DATA/'index.schema.json')
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema,format_checker=FormatChecker()).validate(index)


def build(base=''):
    if not __debug__:
        raise RuntimeError('Run without -O so validation checks are active')
    c=audit.read(DATA/'catalog.json')
    validate(c)
    fw=audit.read(DATA/'fieldwork.json')
    charts=validate_fieldwork(c,fw)
    tests={r['id']:r for r in fw['access']}
    boards={r['id']:r for r in fw['boards']}
    frontier={r['id']:r for r in fw['frontier']}
    if base:
        assert base.startswith('https://') and base.endswith('/') and urlparse(base).netloc
    rows=c['records']
    byslug={r['slug']:r for r in rows}
    specs=audit.read(DATA/'projects.json')
    vocab=audit.read(DATA/'edam.json')
    audit.check(c,fw,specs,vocab)
    projects=list(directory.projects(specs,c,byslug,tests,boards,base,USE,vocab))
    batch=next(p['since'] for p in projects if 'recent' in p['lenses'])
    lenses=dict(directory.LENSES,recent=f'Added in v{batch}')
    project_for={key:p for p in projects for key in p['editions']}
    test_project={key:p for p in projects for key in p['tests']}
    # Existing area links share the finder with the more specific catalogue fields.
    for label in {t['area'] for t in tests.values()} & {p['domain'] for p in test_project.values()}:
        assert {k for k,t in tests.items() if t['area']==label} == {
            k for k,p in test_project.items() if p['domain']==label
        }, 'Ambiguous testing filter for '+label
    reading_for={key:p['editions'][0] for p in projects if p['editions'] for key in p['tests']}
    related_tests={key:s.get('related_tests',[]) for s in specs for key in s.get('editions',[])}
    index={k:c[k] for k in ('title','version','rights','modified','license','identifier')}
    index['projects']=projects
    validate_index(index)
    year=int(c['modified'][:4])
    env=Environment(loader=FileSystemLoader(ROOT/'templates'),autoescape=select_autoescape(['html']),undefined=StrictUndefined,trim_blocks=True,lstrip_blocks=True)
    env.tests['contains']=lambda seq, key: key in seq
    env.globals.update(shared_scores=results.shared_scores, vals_pair=results.vals_pair,
                       report_stats=results.report_stats,frontier=frontier,
                       frontier_names={key:r['name'] for key,r in frontier.items()})
    env.filters['nice']=lambda d: date.fromisoformat(d).strftime('%d %b %Y').lstrip('0')
    (OUT/'benchmarks').mkdir(parents=True,exist_ok=True)
    (OUT/'.nojekyll').write_text('')
    (OUT/'compare').mkdir(exist_ok=True)
    (OUT/'assets').mkdir(exist_ok=True)
    for name in ['site.css','index.js','live.js','chart.js','mark.svg']:
        shutil.copyfile(ROOT/'assets'/name, OUT/'assets'/name)
    (OUT/'assets/clusters.svg').write_text(art())
    for name in ['catalog.json','catalog.schema.json','fieldwork.json','fieldwork.schema.json','index.schema.json','edam.json']:
        shutil.copyfile(DATA/name, OUT/name)
    for name in ['LICENSE-CODE','LICENSE-CONTENT.md','CITATION.cff','CHANGELOG.md']:
        shutil.copyfile(ROOT/name, OUT/name)
    def link(slug):
        return f'benchmarks/{slug}.html'
    def write_csv(name, fields, records):
        with (OUT/name).open('w',encoding='utf-8',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore',lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)

    (OUT/'index.json').write_text(dump(index))
    write_csv('index.csv',directory.FIELDS,(directory.flatten(p,c) for p in projects))
    write_csv('catalog.csv', COLUMNS, (
        dict(r, edam_uri=r['edam']['uri'],source=r['sources'][0]['url'],
             source_locator=r['sources'][0]['locator'],record=base+link(r['slug']),
             version=c['version'],rights=c['rights'],license=c['license'])
        for r in rows))
    write_csv('sources.csv', SOURCE_COLUMNS, (
        dict(source,identifier=r['identifier'],name=r['name'],edition=r['edition'],version=c['version'])
        for r in rows for source in r['sources']))

    fields=['identifier','name','area','tool','access','gate','scope','checked','source','record','version','rights','license']
    write_csv('access.csv',fields,(
        dict(r,source=r['links'][0][1],record=base+'test.html#'+r['id'],
             version=c['version'],rights=c['rights'],license=c['license']) for r in tests.values()))

    def term(r):
        return {'@type':'DefinedTerm','name':r['edam']['label'],'@id':r['edam']['uri']}

    licence={'@id':c['license']}
    def entity(r):
        refs=[{'@id':src['url'],'@type':'CreativeWork','name':src['title'],
               'description':src['role']+' · '+src['locator']} for src in r['sources']]
        return {'@id':r['identifier'],'@type':'Article','identifier':r['identifier'],
                'name':r['name']+' · '+r['edition'],'headline':r['question'],
                'description':r['finding']+' '+r['limit'],'url':base+link(r['slug']),
                'dateModified':r['reviewed'],'about':term(r),'isPartOf':{'@id':c['identifier']},
                'citation':refs,PROV+'wasDerivedFrom':[{'@id':src['url']} for src in r['sources']],
                'keywords':r['keywords'],'license':licence,DCT+'rights':c['rights'],'inLanguage':'en',
                'version':c['version'],'creativeWorkStatus':r['review']}

    def field_entity(a, page):
        if page=='frontier':
            sources=[u for r in a['reports'] for u in [r['source'],*[v for _,v in r['evidence']]]]
        elif page=='results':
            sources=[a['source'],*[u for _,u in a.get('evidence',[])]]
        else:
            sources=[u for _,u in a['links']]
        return {'@id':a['identifier'],'@type':'CreativeWork','name':a['name'],'identifier':a['identifier'],
                'url':base+page+'.html#'+a['id'],'dateModified':a['checked'],'description':a['question'],
                'license':licence,PROV+'wasDerivedFrom':[{'@id':u} for u in sources]}

    def project_entity(p):
        parts=[entity(byslug[key]) for key in p['editions']]
        parts.extend(field_entity(tests[key],'test') for key in p['tests'])
        if p['board']:
            parts.append(field_entity(boards[p['board']],'results'))
        return {'@id':p['identifier'],'@type':'CreativeWork','identifier':p['identifier'],
                'name':p['name'],'url':p['record'],'description':p['task'],
                'about':[{'@type':'DefinedTerm','@id':uri,'name':label,
                          'inDefinedTermSet':{'@id':vocab['source']}}
                         for uri,label in zip(p['edam_uris'],p['edam_labels'])],
                'keywords':[p['domain'],p['stage']], 'isPartOf':{'@id':c['identifier']},
                'version':c['version'], 'hasPart':parts, 'license':licence, DCT+'rights':c['rights']}

    distributions=[]
    for path,name in [('index.json','Unified benchmark index'),('index.csv','Unified benchmark index table'),
                      ('catalog.json','Guides and briefs'),('catalog.csv','Edition table'),('sources.csv','Evidence and sources'),
                      ('fieldwork.json','Access records and comparison snapshots'),('access.csv','Access directory')]:
        distributions.append({'@type':'DataDownload','@id':base+path,'contentUrl':base+path,
            'encodingFormat':'application/json' if path.endswith('.json') else 'text/csv',
            'name':name,'license':licence,'contentSize':str((OUT/path).stat().st_size)+' bytes',DCAT+'downloadURL':{'@id':base+path}})
    desc='Find benchmarks by biological task. Check results for a model or method, see who can run each test and understand what a score means.'
    meta={'@context':CONTEXT,'@type':'Dataset','@id':c['identifier'],'identifier':c['identifier'],
          'name':c['title'],'url':base+'index.html','description':desc,'version':c['version'],
          'dateModified':c['modified'],'inLanguage':'en','creator':{'@type':'Person','name':c['steward']},
          'license':licence,DCT+'rights':c['rights'],'keywords':['life sciences','benchmarking','bioinformatics','biotechnology','reproducibility'],
          'distribution':distributions,'hasPart':[project_entity(p) for p in projects],
          DCAT+'distribution':[{'@id':f['@id']} for f in distributions],'creativeWorkStatus':c['status']}
    for dist in distributions:
        if dist['encodingFormat']=='application/json':
            schema=Path(dist['contentUrl']).stem+'.schema.json'
            dist[DCT+'conformsTo']={'@id':base+schema}
    # A canonical URL alone cannot establish profile conformance or licensing.
    meta[DCT+'references']={'@id':PROFILE}
    pages=[]
    dictionary=json.loads((DATA/'catalog.schema.json').read_text())['$defs']['record']['properties']
    def render(template,path,**options):
        pages.append(path)
        view=env.get_template(template).render(
            c=c,rows=rows,by=byslug,tests=tests,boards=boards,labels=ACCESS,route=ROUTE,projects=projects,
            project_for=project_for,test_project=test_project,reading_for=reading_for,related_tests=related_tests,vocab=vocab,
            unmapped=[p for p in projects if not p['edam_uris']],
            domains=sorted({r['domain'] for r in projects}),stages=sorted({r['stage'] for r in projects}),
            kinds=sorted({r['design'] for r in projects}),year=year,lenses=lenses,scorable=sorted(directory.SCORABLE),
            result_kinds=sorted({p['result_kind'] for p in projects if p['result_kind']}),
            years=sorted({r['report_year'] for r in rows if r['report_year']},reverse=True),
            base=base,cols=directory.FIELDS,use=USE,dictionary=dictionary,link=link,root='../' if '/' in path else '',
            url=base+path if base else None,description=options.pop('description',desc),**options)
        (OUT/path).write_text(view)

    meta['subjectOf']=[]
    def teaching_page(section,title,aim,slugs=(),minutes=0,pair=None):
        path=section+'.html'
        stable='urn:uuid:'+str(uuid.uuid5(uuid.UUID(c['identifier']),section))
        collections={'results':boards,'test':tests,'frontier':frontier}
        page_type='LearningResource' if minutes else ('CollectionPage' if section=='questions' or section in collections else 'AboutPage')
        page={'@context':CONTEXT,'@id':stable,'@type':page_type,'name':title,
              'url':base+path if base else Path(path).name,'description':aim,
              'keywords':['life sciences','benchmarking','data interpretation'],'identifier':stable,
              'creator':meta['creator'],'inLanguage':'en','dateModified':c['modified'],
              'license':licence,DCT+'rights':c['rights'],'about':[{'@id':c['identifier']}],'version':c['version']}
        if section in collections:
            collection=collections[section]
            page['hasPart']=[field_entity(a,section) for a in collection.values()]
            if section=='frontier':
                page['isBasedOn']=[{'@id':b['source']} for b in charts]
                page['citation']=[{'@id':url,'name':name} for name,url in fw['open_weights'].items()]
        if minutes:
            topics={byslug[k]['edam']['uri']:term(byslug[k]) for k in slugs}
            page['about']+=list(topics.values())
            page.update(teaches=aim,learningResourceType='Discussion' if pair else 'Tutorial',
                        timeRequired=f'PT{minutes}M',educationalLevel='Introductory',
                        audience={'@type':'Audience','audienceType':'Life science researchers and instructors'},
                        isBasedOn=[{'@id':byslug[k]['identifier']} for k in slugs])
            page[DCT+'references']={'@id':TRAINING}
        entry={'@id':stable,'@type':page_type,'name':title,'url':base+path}
        # Frontier reports span projects. Describe them once under their collection.
        if section=='frontier':
            entry['hasPart']=page['hasPart']
        meta['subjectOf'].append(entry)
        nav='results' if section=='frontier' else section
        render('compare.html' if pair else path,path,nav='questions' if pair else nav,
               charts=charts,weights=fw['open_weights'],
               title=title,metadata=page,description=aim,pair=pair,minutes=minutes)

    teaching_page('results','Model and method results',
                  'Look up a model or method in selected comparisons, see who ran each evaluation and visit the full results.')
    teaching_page('frontier','Frontier model comparisons',
                  'Compare scores from model releases and independent evaluations. Check the latest Vals AI results and see what the scores mean for life science.')
    teaching_page('test','Testing options and access',
                  'Find datasets, scoring routes and access conditions for research tools and agents.')
    teaching_page('basics','How benchmarks work',
                  'Distinguish a benchmark from a leaderboard, recognise exposure to test questions and ask what remains hidden.',
                  ['open-problems','cell-tracking','proteingym'],4)
    teaching_page('walkthrough','One single-cell study, four questions',
                  'Distinguish measurement, integration, prediction and interpretation in single-cell analysis.',ROUTE,15)
    teaching_page('reading','How to read a benchmark score',
                  'Choose a denominator, inspect a data split and interpret benchmark scores.',
                  ['proteingym','virtual-cell-2026','open-problems','giab','openadmet-expansionrx'],10)
    teaching_page('about','About, data and FAIR',
                  'Understand selection, community use, evidence, data access, metadata and reuse terms.')
    teaching_page('questions','Start with a research question',
                  'Choose a biological question and see what two related benchmarks can tell you.')
    for pair in c['comparisons']:
        teaching_page('compare/'+pair['slug'],pair['title'],pair['bridge'],
                      [side['record'] for side in pair['sides']],5,pair)

    (OUT/'metadata.jsonld').write_text(dump(meta))
    render('index.html','index.html',nav='index',title=c['title'],metadata=meta,index=index)
    for r in rows:
        related=[a for a in rows if a['domain']==r['domain'] and r!=a]
        related.sort(key=lambda x:(x['name']!=r['name'],x['format']!='Guide'))
        if not related: related=[a for a in rows if a['stage']==r['stage'] and a!=r]
        pairs=[p for p in c['comparisons'] if any(side['record']==r['slug'] for side in p['sides'])]
        record={'@context':CONTEXT,**entity(r),'url':base+link(r['slug']) if base else r['slug']+'.html'}
        render('entry.html',link(r['slug']),nav='index',title=r['name']+' · '+r['edition'],
               metadata=record,r=r,related=related[:3],pairs=pairs,description=r['question']+' '+r['finding'])
    if base:
        urls=[base+f for f in sorted(pages)]
        (OUT/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+escape(u)+'</loc></url>' for u in urls)+'</urlset>')
    elif (OUT/'sitemap.xml').is_file():
        (OUT/'sitemap.xml').unlink()
    names=[p for p in sorted(OUT.rglob('*')) if p.is_file() and p.name not in ['SHA256SUMS','.DS_Store']]
    (OUT/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(OUT)}\n' for p in names))
    print(f"{c['title']} {c['version']} · {len(projects)} index entries · {len(rows)} readings · {sum('guide' in r for r in rows)} guides · {len(names)} files")
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--base',default='',help='Canonical HTTPS root ending in / for release builds. Also updates README links to the site.')
    base=cli.parse_args().base
    # Keep reader links in sync when moving between local and hosted builds.
    previous=OUT/'metadata.jsonld'
    old_root=audit.read(previous)['url'].removesuffix('index.html') if previous.exists() else ''
    build(base)
    if base or old_root:
        readme=ROOT/'README.md'
        text=readme.read_text(encoding='utf-8')
        prefix=base or 'docs/'
        linked=text.replace(']('+(old_root or 'docs/'), ']('+prefix)
        if base:
            linked=linked.replace('](docs/', ']('+prefix)
        if linked!=text:
            readme.write_text(linked, encoding='utf-8')
            print('README links now point to '+prefix+' · review the diff before publishing.')
