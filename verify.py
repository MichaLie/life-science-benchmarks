"""Verify the generated site and linked catalogue without network access."""
import csv, hashlib, json, re, tempfile
from pathlib import Path
from urllib.parse import urlsplit, unquote, urlencode
from bs4 import BeautifulSoup
import yaml
import uuid
import build
import directory
import results
from collections import Counter

site=build.OUT
def load(name):
    return json.loads((site/name).read_text())

def ensure(test,message):
    if not test: raise ValueError(message)

def check_readme(text, pages, base):
    """Check page links, including deep links, against this build without going online."""
    prefix=base or 'docs/'
    links=re.findall(r'\]\(([^\s)]+)\)',text)
    for name in ['index','results','frontier','test','reading','basics','questions','walkthrough','about']:
        ensure(any(urlsplit(link).path==urlsplit(prefix+name+'.html').path and link.startswith(prefix)
                   for link in links), 'README needs a link to '+name+'.html')
    for link in links:
        if link.startswith(prefix):
            url=urlsplit(link[len(prefix):])
            dest=(site/unquote(url.path)).resolve()
            ensure(dest.is_relative_to(site) and dest.is_file(),'Missing guide file in README: '+link)
            if url.fragment:
                ensure(dest in pages and pages[dest].find(id=unquote(url.fragment)), 'Broken README anchor: '+link)
        else:
            url=urlsplit(link)
            ensure(not link.startswith('docs/'), 'Use the canonical site for README links: '+link)
            if url.scheme=='https':
                continue
            dest=(build.ROOT/unquote(url.path)).resolve()
            ensure(not url.scheme and not url.netloc and dest.is_relative_to(build.ROOT) and dest.exists(),
                   'Missing repository file in README: '+link)
            if url.fragment:
                headings=re.findall(r'^#+ (.+)$',dest.read_text(),re.M)
                ensure(url.fragment in {re.sub(r'[^\w -]','',h.lower()).replace(' ','-') for h in headings},
                       'Broken repository heading in README: '+link)
    print(f'Checked {len(links)} README links and images.')


def check_model_chart(page,lookup,fieldwork):
    """The visible numbers, bars, lookup and public sources must agree."""
    meta=json.loads(page.select_one('script[type="application/ld+json"]').string)
    charts=results.model_chart(fieldwork)
    cards=fieldwork['open_weights']
    ensure([r['@id'] for r in meta['isBasedOn']]==[c['source'] for c in charts],'Missing graph sources')
    ensure({r['name']:r['@id'] for r in meta['citation']}==cards,'Incorrect model card metadata')
    ensure([a['href'] for a in page.select('.graph-method a[href^="https:"]')]==list(cards.values()),'Missing weight links')
    options={o.get_text() for o in page.select('#model-chart option')}
    ensure({o.get_text() for o in page.select('#weight-choice option')}==set(cards),'Missing weight choices')
    link=lookup.find('a',href='frontier.html#model-chart')
    ensure(link and set(json.loads(link['data-names']))==options,'Graph search differs from controls')
    ensure([p['data-plot'] for p in page.select('#model-chart figure')]==[c['id'] for c in charts],'Graph selector drift')
    for chart in charts:
        plot=page.find('figure',attrs={'data-plot':chart['id']})
        ensure(plot['data-reviewed']==chart['checked'] and plot['data-updated']==chart['updated']
               and plot.a['href']==chart['source'],'Incorrect graph source or date')
        ensure(options=={r['name'] for r in chart['rows']},'Inconsistent graph selection')
        for item,row in zip(chart['rows'],plot.select('tbody tr'),strict=True):
            name=item['name']
            value=str(item['score'])+'%'
            ensure(row['data-model']==row.th.span.get_text()==name and int(row['data-position'])==item['position']
                   and ('open-model' in row.get('class',[]))==(name in cards)
                   and row.select_one('.track span')['style']=='width:'+value
                   and row.select_one('.value').get_text()==value,'Graph drift for '+name)


def check_frontier(page,lookup,topics,root,identities):
    """Keep provenance, names, precision, ties and absent scores in each report."""
    meta=json.loads(page.select_one('script[type="application/ld+json"]').string)
    ensure(meta['@type']=='CollectionPage' and len(meta['hasPart'])==len(topics),'Missing frontier metadata')
    for topic,part in zip(topics,meta['hasPart']):
        key=topic['id']
        ensure(part['@id']==topic['identifier'] and part['@id'] not in identities,'Frontier identity drift')
        identities.add(part['@id'])
        ensure(part['url']==root+'frontier.html#'+key and part['dateModified']==topic['checked'],'Frontier record drift')
        names={name for report in topic['reports'] for name,_ in report['rows']}
        link=lookup.find('a',href='frontier.html#'+key)
        ensure(link and set(json.loads(link['data-names']))==names,'Missing search names for '+key)
        section=page.find(id=key)
        if key=='terminal-science':
            releases=[r for r in topic['reports'] if r['kind']=='Release']
            board=next(r for r in topic['reports'] if r['publisher']=='Vals AI')
            ensure(releases[0]['publisher']=='Anthropic' and
                   [name for name,_ in releases[0]['rows'][:2]]==['Claude Opus 5.6','GPT-6.3 Astra'] and
                   releases[0].get('leader_se') and results.report_stats(board)['leaders']==2 and
                   all(name.startswith('GPT-') for name,_ in board['rows'][:2]),'Review frontier opening and uncertainty labels')
        ensure(section['data-checked']==topic['checked'] and topic['reading'] in section.get_text(),'Missing reading for '+key)
        ensure(len(section.select('.report'))==len(topic['reports']),'Report count changed')
        sources=[]
        for r,block in zip(topic['reports'],section.select('.report')):
            links=[r['source'],*[url for _,url in r['evidence']]]
            sources.extend(links)
            ensure([a['href'] for a in block.select('a')]==links and block.select_one('.setup').get_text()==r['setup'],'Wrong source or setup')
            evidence=block.select('.report-note')
            ensure([a.get_text() for a in evidence]==[label+' ↗' for label,_ in r['evidence']],'Wrong report citation')
            ensure(all(str(a.next_sibling).strip()=='·' for a in evidence[:-1]),'Unseparated report citations')
            ensure(block.select('thead th')[-1].get_text()==r['metric'],'Metric drift')
            if 'source_rows' in r:
                positions=', '.join(map(str,r['source_rows']))
                note=r.get('tie_note','Gaps in the source order are intentional.')
                ensure(block.caption and block.caption.get_text()==f'Selected rows {positions}. {note}','Selection or tie note drift')
            expected=[[name,'Unreported' if score is None else score+('%' if r['unit']=='%' else '')] for name,score in r['rows']]
            ensure([[row.th.span.get_text(),row.td.get_text()] for row in block.select('tbody tr')]==expected,'Wrong scores for '+key)
            n=results.report_stats(r)['leaders']
            ensure([row.get('class',[]) for row in block.select('tbody tr')]==[['leading']]*n+[[]]*(len(expected)-n),'Wrong leading rows')
            ensure([label.get_text() for label in block.select('.rank')]==['First' if n==1 else 'Tied first']*n,'Missing tie')
        ensure(part[build.PROV+'wasDerivedFrom']==[{'@id':url} for url in sources],'Incomplete source provenance')


def run():
    c=load('catalog.json')
    build.validate(c)
    fw=load('fieldwork.json')
    build.validate_fieldwork(c,fw)
    rows=c['records']
    pages={f.resolve():BeautifulSoup(f.read_text(),'html.parser') for f in site.rglob('*.html')}
    check=set()
    for line in (site/'SHA256SUMS').read_text().splitlines():
        sha,name=line.split('  ',1)
        p=site/name
        ensure(p.resolve().is_relative_to(site),name)
        ensure(hashlib.sha256(p.read_bytes()).hexdigest()==sha,name+' checksum mismatch')
        check.add(p)
    ensure(check=={p for p in site.rglob('*') if p.is_file() and p.name not in ['SHA256SUMS','.DS_Store']},'manifest out of sync')
    for f in check:
        ensure(f.suffix.lower() not in ['.pdf','.txt','.docx','.zip'],f'Unapproved material {f.name}')
        ensure(not any(x in f.read_text().lower() for x in ['file://','/users/','/fulltext/','/downloads/','life-science-benchmark-research','../manual/','localhost:']),f'Check local path in {f.name}')
    for name in ['catalog.json','catalog.schema.json','fieldwork.json','fieldwork.schema.json','index.schema.json','edam.json','CITATION.cff','LICENSE-CONTENT.md','LICENSE-CODE','CHANGELOG.md']:
        original=(build.DATA if name.endswith('.json') else build.ROOT)/name
        ensure((site/name).read_bytes()==original.read_bytes(),name+' stale')
    for f,doc in pages.items():
        ids=[t['id'] for t in doc.find_all(id=True)]
        ensure(len(ids)==len(set(ids)),f'Duplicate ID {f}')
        ensure(len(doc.select('h1'))==1 and doc.html['lang']=='en',f'Page title or language {f}')
        for tag in doc.select('[href],[src]'):
            link=urlsplit(tag.get('href') or tag['src'])
            if link.scheme in ['http','https']: continue
            ensure(not link.scheme and not link.netloc,'Unexpected link scheme')
            dest=(f.parent/unquote(link.path)).resolve() if link.path else f
            ensure(dest.is_relative_to(site) and dest.is_file(),f'{f} links to {dest}')
            if link.fragment:
                ensure(dest in pages and pages[dest].find(id=unquote(link.fragment)),f'Bad fragment {dest} {link.fragment}')
    actual={p.stem for p in (site/'benchmarks').glob('*.html')}
    ensure(actual=={r['slug'] for r in rows},'Unlisted or missing benchmark page')
    comparisons=c['comparisons']
    ensure({p.stem for p in (site/'compare').glob('*.html')}=={pair['slug'] for pair in comparisons},'Unlisted or missing comparison')
    by={r['slug']:r for r in rows}
    for pair in comparisons:
        doc=pages[site/'compare'/(pair['slug']+'.html')]
        ensure(doc.h1.get_text()==pair['title'],'Wrong pair title')
        ensure(len(doc.select('.duo section'))==2,'Paired reading missing a comparison')
        for side,section in zip(pair['sides'],doc.select('.duo section')):
            r=by[side['record']]
            ensure(section.select_one('.original')['href']==r['sources'][0]['url'],'Wrong original')
            method_urls=[s['url'] for s in r['sources'] if s['role']=='Scoring methods'] if 'methods_link' in side else []
            ensure([a['href'] for a in section.select('.methods-link')]==method_urls,'Wrong paired evidence link')
            ensure(section.select_one('.read-entry')['href']=='../benchmarks/'+r['slug']+'.html','Wrong comparison link')
            ensure(side['where'] in section.get_text() and side['note'] in section.get_text(),'Missing locator or interpretation')
    top=pages[site/'index.html']
    meta=load('metadata.jsonld')
    ensure(meta==json.loads(top.select_one('script[type="application/ld+json"]').string),'Metadata drift')
    ensure(rows==json.loads(top.find(id='search-data').string),'Search data drift')
    ensure(json.loads(top.find(id='more-results')['data-topics'])=={t['id']:t['name'] for t in fw['frontier']},
           'Frontier search links drifted from their benchmark names')
    relation=build.DCT+'references'
    ensure(set(['@context','@type','@id','identifier','name','description','keywords',build.DCT+'rights','url',relation])<=meta.keys(),'Missing Dataset fields')
    ensure(meta[relation]['@id']==build.PROFILE,'Wrong Bioschemas version')
    ensure(meta['version']==c['version'] and meta['dateModified']==c['modified'],'Wrong dataset version')
    for dist in meta['distribution']:
        p=site/urlsplit(dist['@id']).path.split('/')[-1]
        ensure(dist['contentSize']==str(p.stat().st_size)+' bytes' and dist['contentUrl']==dist['@id'],'Distribution drift')
    cites=yaml.safe_load((site/'CITATION.cff').read_text())
    licence={'@id':'https://creativecommons.org/licenses/by/4.0/'}
    ensure(cites['license']=='CC-BY-4.0' and c['license']==licence['@id']==fw['license']
           and meta['license']==licence and all(d['license']==licence for d in meta['distribution']),
           'Inconsistent licence for original material')
    ensure((site/'LICENSE-CODE').read_text().startswith('MIT License\n') and
           licence['@id'] in (site/'LICENSE-CONTENT.md').read_text(), 'Check licence texts')
    ensure((site/'.nojekyll').exists(), 'Preserve the static files on GitHub Pages')
    if meta['url'].startswith('https:'):
        ensure(cites['url']==meta['url'].removesuffix('index.html'), 'Wrong citation URL')
        ensure(cites['date-released']==c['modified'],'Wrong release date')
        ensure((site/'sitemap.xml').exists(), 'Missing public sitemap')
    ensure(len(meta['distribution'])==7,'Missing export')
    ensure(cites['version']==c['version'] and cites['identifiers'][0]['value']==c['identifier'],'Stale citation')
    ensure(f"## {c['version']} " in (site/'CHANGELOG.md').read_text(),'Missing changelog entry')
    with (site/'catalog.csv').open(newline='',encoding='utf-8') as fp:flat=list(csv.DictReader(fp))
    articles={a['@id']:a for project in meta['hasPart'] for a in project['hasPart'] if a['@type']=='Article'}
    ensure(len(flat)==len(rows)==len(articles),'Reading count drift')
    index=load('index.json')
    build.validate_index(index)
    vocab=load('edam.json')
    projects=index['projects']
    ensure(json.loads(top.find(id='directory-data').string)==index,'Search index drift')
    ensure(all(index[k]==c[k] for k in index if k!='projects'),'Index metadata mismatch')
    ensure(json.loads(top.find(id='export-cols').string)==directory.FIELDS,'Index columns differ')
    with (site/'index.csv').open(newline='',encoding='utf-8') as fp:
        exported=list(csv.DictReader(fp))
    items=top.select('#rows li')
    ensure(len(projects)==len(items)==len(exported)==len(meta['hasPart']),'Index count drift')
    overview=(build.ROOT/'README.md').read_text()
    check_readme(overview,pages,meta['url'].removesuffix('index.html'))
    prefix=meta['url'].removesuffix('index.html') or 'docs/'
    recent=next(p['since'] for p in projects if 'recent' in p['lenses'])
    label='Added in v'+recent
    url='index.html?view=recent#catalogue'
    ensure(top.select_one('[data-lens="recent"]').get_text().startswith(label+' ') and
           pages[site/'about.html'].find('a',href=url).get_text()==label and
           f'[{label}]({prefix}{url})' in overview,'Check the version label on the additions filter and its links')
    for domain in {p['domain'] for p in projects}:
        group=[p for p in projects if p['domain']==domain]
        url=prefix+'index.html?'+urlencode({'domain':domain})+'#catalogue'
        names=', '.join(p['name'] for p in group)
        total=sum(p['scorable'] for p in group)
        ensure(f'| [{domain}]({url}) | {names} | {total} of {len(group)} |' in overview,
               'Refresh the field overview in README for '+domain)
    guides=sum(r['format']=='Guide' for r in rows)
    for expected in [f"{c['status']} {c['version']}",f"Search all {len(projects)} entries",
                     f"{len(projects)} entries across {len({p['domain'] for p in projects})} fields",
                     f"{len(rows)} readings include {guides} worked guides and {len(rows)-guides} short briefs",
                     f"{len(fw['boards'])} checked source tables and {len(fw['access'])} testing routes",
                     f"{sum(bool(p['result_url']) for p in projects)} entries with results",
                     f"{sum(bool(p['tests']) for p in projects)} entries with testing information",
                     f"{sum(p['scorable'] for p in projects)} let you score a run, try a subset or submit results"]:
        ensure(expected in overview,'Update the README summary: '+expected)
    ensure(cites['title']==c['title'] and meta['creator']['name']==c['steward'],'Attribution drift')
    for stem in ('index','catalog','fieldwork'):
        prefix=meta['url'].removesuffix('index.html')+stem
        ensure(any(d['contentUrl']==prefix+'.json' and d.get(build.DCT+'conformsTo',{}).get('@id')==prefix+'.schema.json'
                   for d in meta['distribution']),'Missing schema link for '+stem)
    pool=rows+fw['access']+fw['boards']
    ensure(Counter(i for p in projects for i in p['member_ids'])==Counter(r['identifier'] for r in pool),
           'Every reading, access route and board must appear exactly once')
    ids={p['identifier'] for p in projects}
    ensure(len(ids)==len(projects) and not ids.intersection(r['identifier'] for r in pool),'Project UUID collision')
    for button in top.select('[data-lens]'):
        count=sum(button['data-lens'] in p['lenses'] for p in projects)
        ensure(int(button.b.string)==count,'Incorrect index total')
    root=meta['url'].removesuffix('index.html')
    routes={r['id']:r for r in fw['access']}
    boards={r['id']:r for r in fw['boards']}
    for i,(p,line,item) in enumerate(zip(projects,exported,items)):
        ensure(item['id']=='item-'+p['slug'] and p['record']==root+'index.html#'+item['id'],'Index link drift')
        ensure(int(item['data-index'])==i and item.select_one('.record-name').text==p['name'],'Index order drift')
        members=[by[k] for k in p['editions']]+[routes[k] for k in p['tests']]
        if p['board']: members.append(boards[p['board']])
        ensure([r['identifier'] for r in members]==p['member_ids'],'Index membership drift')
        expected_id=uuid.uuid5(uuid.UUID(c['identifier']), 'index/'+p['slug']).urn
        ensure(p['identifier']==expected_id,'Inconsistent project UUID for '+p['slug'])
        entity=meta['hasPart'][i]
        ensure(entity['description']==p['task']==item.select_one('.task').get_text(),'Task description differs for '+p['slug'])
        explanation=item.select_one('.meaning').get_text(' ',strip=True)
        ensure(p['question'] in explanation,'Missing project question for '+p['slug'])
        evidence={a['href'] for a in item.select('.meaning .evidence-link')}
        ensure(evidence,'Missing link to evidence for '+p['slug'])
        if p['editions']:
            for ed in p['editions']:
                ensure(by[ed]['finding'] in explanation and by[ed]['limit'] in explanation,'Missing study context for '+ed)
                ensure('benchmarks/'+ed+'.html#evidence' in evidence,'Incorrect evidence link for '+ed)
        elif p['board']:
            ensure(boards[p['board']]['limit'] in explanation,'Missing comparison limits for '+p['slug'])
            ensure(boards[p['board']]['source'] in evidence,'Missing board source for '+p['slug'])
        else:
            ensure(all(routes[t]['check'] in explanation for t in p['tests']),'Missing route limits for '+p['slug'])
            ensure(all(routes[t]['links'][0][1] in evidence for t in p['tests']),'Missing route source for '+p['slug'])
        ensure([span.get_text() for span in item.select('.test-option span:not([aria-hidden])')]==
               [routes[t]['tool']+' · '+routes[t]['gate'] for t in p['tests']],'Incorrect tool or access for '+p['slug'])
        ensure(bool(item.select_one('.no-route'))==(not p['tests']),'Testing availability drift for '+p['slug'])
        ensure(entity['@id']==p['identifier']==entity['identifier'] and entity['url']==p['record'],'Project identifier or URL drift')
        ensure([a['@id'] for a in entity['hasPart']]==p['member_ids'],'JSON-LD membership drift')
        ensure(entity['license']==licence and all(a['license']==licence for a in entity['hasPart']),
               'Project or member licence drift')
        ensure([a['@id'] for a in entity['about']]==p['edam_uris'] and
               [a['name'] for a in entity['about']]==p['edam_labels'],'JSON-LD EDAM drift')
        ensure(p['edam_version']==vocab['version'] and p['edam_labels']==[vocab['topics'][u.split('/')[-1]] for u in p['edam_uris']],'Unknown EDAM mapping')
        for field in ('tools','gates','access','route_labels','test_urls'):
            ensure(len(p[field])==len(p['tests']),'Misaligned testing field '+field)
        ensure([(routes[t]['tool'],routes[t]['access'],routes[t]['gate']) for t in p['tests']]==
               list(zip(p['tools'],p['access'],p['gates'])),'Testing conditions drift')
        ensure(p['formats']==[by[k]['format'] for k in p['editions']],'Reading format drift')
        ensure(p['scorable']==any(routes[k]['access'] in directory.SCORABLE for k in p['tests']),'Scoring claim drift')
        ensure(line=={k:str(v) for k,v in directory.flatten(p,c).items()},'Index CSV drift')
        ensure(not any(re.match(r'^\s*[=+@-]',v) for v in line.values()),'Possible formula in index CSV')
        links=[[a['href'] for a in cell.select('a')] for cell in item.select('.paths-cell')]
        expected=[[p['result_url']] if p['result_url'] else [],p['test_urls'],p['reading_urls']]
        ensure(links==[[url.removeprefix(root) for url in group] for group in expected],'Index links drift')
        ensure(links[1]==['test.html#'+k for k in p['tests']],'Testing shortcut mismatch')
        ensure(links[2]==['benchmarks/'+k+'.html' for k in p['editions']],'Edition shortcut mismatch')
        if p['board']:ensure(links[0]==['results.html#'+p['board']],'Snapshot shortcut mismatch')

    with (site/'sources.csv').open(newline='',encoding='utf-8') as fp:
        sources=list(csv.DictReader(fp))
    expected_sources=[(r,s) for r in rows for s in r['sources']]
    ensure(len(sources)==len(expected_sources),'Source count drift')
    for line,(r,s) in zip(sources,expected_sources):
        expected={**s, 'identifier':r['identifier'], 'name':r['name'],'edition':r['edition'],'version':c['version']}
        ensure(line=={k:str(expected.get(k,'')) for k in build.SOURCE_COLUMNS},'Source export mismatch')
        ensure(not any(re.match(r'^\s*[=+@-]',v) for v in line.values()),'Possible formula in source export')
    for item,line in zip(rows,flat):
        entity=articles[item['identifier']]
        f=site/'benchmarks'/(item['slug']+'.html')
        guide=pages[f]
        ensure(entity['@id']==line['identifier']==item['identifier'],'Identifier mismatch')
        ensure(line['edam_uri']==entity['about']['@id']==item['edam']['uri'],'Wrong EDAM mapping')
        ensure(line['source']==item['sources'][0]['url'],'Missing primary source')
        ensure(line['rights']==c['rights'] and line['license']==c['license'] and line['version']==c['version'],'CSV metadata')
        ensure(not any(re.match(r'^\s*[=+@-]',v) for v in line.values()),'Possible spreadsheet formula')
        ensure(guide.select_one('.trust p').get_text()==item['check'],f'Check missing in {f}')
        ensure([a['href'] for a in guide.select('#evidence ol a')]==[s['url'] for s in item['sources']],f'Incorrect citations in {f}')
        local=json.loads(guide.select_one('script[type="application/ld+json"]').string)
        locator=local['url']
        expected=entity['url']
        ensure((locator if locator.startswith('https:') else 'benchmarks/'+locator)==expected,'Wrong record self-link')
        ensure(local=={'@context':build.CONTEXT,**entity,'url':locator},'Record metadata drift')
    root=meta['url'].removesuffix('index.html')
    training={'basics','reading','walkthrough',*['compare/'+p['slug'] for p in comparisons]}
    ensure({item['url'] for item in meta['subjectOf']}=={root+s+'.html' for s in training|{'test','results','frontier','about','questions'}},'Page index mismatch')
    frontier_meta=next(item for item in meta['subjectOf'] if item['url']==root+'frontier.html')
    embedded=json.loads(pages[site/'frontier.html'].select_one('script[type="application/ld+json"]').string)
    ensure(frontier_meta['hasPart']==embedded['hasPart'],'Frontier metadata drift')
    identities=set(ids)
    field_entities={a['@id']:a for project in meta['hasPart'] for a in project['hasPart'] if a['@type']!='Article'}
    extra=json.loads(top.find(id='extras-data').string)
    for i,(name,group) in enumerate([('results','boards'),('test','access')]):
        page=pages[site/(name+'.html')]
        md=json.loads(page.select_one('script[type="application/ld+json"]').string)
        ensure(list(extra[i].keys())==sorted(r['id'] for r in fw[group]),'Search extras drift')
        ensure(len(md['hasPart'])==len(fw[group]),'Missing collection metadata')
        if group=='boards':
            ensure(f"Search {len(fw[group])} checked comparisons" in page.select_one('.section-title').get_text(),
                   'Review the comparison count and date wording')
        for r,part in zip(fw[group],md['hasPart']):
            ensure(extra[i][r['id']]==r,'Stale search record')
            ensure(r['identifier']==part['@id'] and part['@id'] not in identities,'Duplicate part or wrong ID')
            ensure(part==field_entities[part['@id']],'Fieldwork metadata differs from index')
            identities.add(part['@id'])
            ensure(part['url']==root+name+'.html#'+r['id'],'Wrong record URL')
            block=page.find(id=r['id'])
            ensure(block and r['question'] in block.get_text(),'Missing entry')
            if group=='boards':
                ensure(block.select_one('.numbers a')['href']==r['source'],'Missing original board')
                ensure([[x.get_text() for x in tr.select('th,td')] for tr in block.select('.numbers tr')]==[r['columns'],*r['rows']],'Wrong results')
                caption=block.select_one('.numbers caption')
                ensure((caption.get_text() if caption else None)==r.get('selection'),'Wrong row selection')
                ensure([a['href'] for a in block.select('.explain details a')]==[url for _,url in r.get('evidence',[])],'Wrong board evidence')
                if 'coverage_check' in r:
                    derived=[[x.get_text() for x in tr.select('th,td')] for tr in block.select('#same-tests tbody tr')]
                    ensure(derived==results.shared_scores(r)['rows'],'Wrong comparison on shared tests')
            else:
                ensure([a['href'] for a in block.select('.sources a')]==[url for label,url in r['links']],'Missing test link')
    check_frontier(pages[site/'frontier.html'],pages[site/'results.html'].find(id='matching-reports'),fw['frontier'],root,identities)
    check_model_chart(pages[site/'frontier.html'],pages[site/'results.html'].find(id='matching-reports'),fw)
    with (site/'access.csv').open(newline='',encoding='utf-8') as fp:
        access=list(csv.DictReader(fp))
    ensure(len(access)==len(fw['access']),'Access count drift')
    for item,line in zip(fw['access'],access):
        expected={**item,'source':item['links'][0][1],'record':root+'test.html#'+item['id'],'version':c['version'],'rights':c['rights'],'license':c['license']}
        ensure(all(expected[k]==v for k,v in line.items()),'Access CSV drift')
        ensure(not any(re.match(r'^\s*[=+@-]',v) for v in line.values()),'Possible formula in access CSV')
    for path,doc in pages.items():
        ensure(all(a['href'].startswith('https:') for a in doc.select('a[href]') if '↗' in a.get_text()),
               'External-link arrow on an internal link in '+str(path))
        md=json.loads(doc.select_one('script[type="application/ld+json"]').string)
        ensure(md['@id'] not in identities,'Duplicate identifier')
        identities.add(md['@id'])
        expected=root+str(path.relative_to(site)) if root else path.name
        ensure(md['url']==expected,'Incorrect self-link on '+str(path))
        ensure(md['license']==licence and md[build.DCT+'rights']==c['rights'],'Inconsistent rights statement')
        if str(path.relative_to(site)).removesuffix('.html') in training:
            ensure(md['@type']=='LearningResource' and md[relation]['@id']==build.TRAINING,'Learning resource metadata drift')
            ensure(any(t.get('@type')=='DefinedTerm' for t in md['about']),'Missing topic')
            ensure(md['timeRequired']=='PT'+re.search(r'\d+',doc.select_one('.duration').get_text()).group()+'M','Wrong duration')
            ensure({x['@id'] for x in md['isBasedOn']}<={r['identifier'] for r in rows},'Unknown source')
            ensure(any(t['@id']==md['@id'] for t in meta['subjectOf']),'Teaching identifier mismatch')
    board_doc=pages[site/'results.html']
    pair=results.vals_pair(boards['science'],boards['investigation'])
    ensure([[x.get_text() for x in tr.select('th,td')] for tr in board_doc.select('.flip tbody tr')]==pair,
           'Incorrect Vals comparison or missing leaders')
    for tr in board_doc.select('.flip tbody tr'):
        name=tr.th.get_text()
        for cell,slug in zip(tr.select('td'),['science','investigation']):
            source=next(r for r in fw['boards'] if r['id']==slug)
            expected=next(row[-1] for row in source['rows'] if row[0]==name)
            ensure(cell.get_text()==expected,'Teaching example differs from its board')
    print(f"Verified {len(pages)} pages, {len(projects)} projects, {len(rows)} readings, {len(fw['access'])} access routes, "
          f"{len(fw['boards'])} comparison tables, {len(fw['frontier'])} frontier comparisons, {len(check)} checksums and all local targets.")
    # Build into a blank directory. Stale templates or dates must not pass a release check.
    with tempfile.TemporaryDirectory() as tmp:
        real=build.OUT
        try:
            build.OUT=Path(tmp)
            base=top.select_one('link[rel=canonical]')
            build.build(base['href'].removesuffix('index.html') if base else '')
            ensure((build.OUT/'SHA256SUMS').read_bytes()==(real/'SHA256SUMS').read_bytes(),'Non-reproducible site. Rebuild docs.')
        finally:
            build.OUT=real
    print('Clean rebuild matches byte for byte.')
if __name__=='__main__':run()
