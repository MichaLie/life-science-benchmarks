"""Produce a local review queue. Never modifies the catalogue or publishes anything."""
import argparse, csv, json, sys, time
from pathlib import Path
from datetime import date
from urllib.request import Request, urlopen
from urllib.error import HTTPError

catalogue=json.loads((Path(__file__).resolve().parents[1]/'data/catalog.json').read_text())
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--as-of',type=date.fromisoformat,default=date.today())
parser.add_argument('--online',action='store_true',help='Check public links and look up updates in Crossref for cited DOIs.')
args=parser.parse_args()
cache={}
def request(url,metadata=False):
    req=Request(url,headers={'User-Agent':'LifeScienceBenchmarks/0.1 (catalogue maintenance)'})
    with urlopen(req,timeout=12) as res:
        if metadata:return json.load(res)['message']
        return str(res.status)
def screen(url):
    if url in cache:return cache[url]
    if not args.online:return 'offline','unchecked'
    try:status=request(url)
    except HTTPError as exc:status=f'HTTP {exc.code}'
    except Exception as exc:status=type(exc).__name__
    notices='check publisher or organiser'
    if url.startswith('https://doi.org/'):
        time.sleep(1)
        try:
            d=request('https://api.crossref.org/works/'+url.split('doi.org/')[-1],True)
            flags={k:d[k] for k in ['update-to','updated-by','relation'] if d.get(k)}
            notices=json.dumps(flags,ensure_ascii=False) if flags else 'no update relation returned, check live record'
        except Exception as exc:notices='registry lookup incomplete, check manually ('+type(exc).__name__+')'
    cache[url]=status,notices
    return cache[url]
out=csv.writer(sys.stdout)
out.writerow(['as_of','record','review_state','days_since_check','review_due','role','url','http','metadata_screen'])
for r in catalogue['records']:
    elapsed=(args.as_of-date.fromisoformat(r['reviewed'])).days
    for s in r['sources']:
        out.writerow([args.as_of,r['slug'],r['review'],elapsed,'due' if elapsed>=90 else 'within 90 days',s['role'],s['url'],*screen(s['url'])])

fieldwork=json.loads((Path(__file__).resolve().parents[1]/'data/fieldwork.json').read_text())
for kind,days in [('boards',7),('access',90)]:
    for r in fieldwork[kind]:
        elapsed=(args.as_of-date.fromisoformat(r['checked'])).days
        links=[('Results',r['source']),*r.get('evidence',[])] if kind=='boards' else r['links']
        for label,url in links:
            out.writerow([args.as_of,r['id'],kind,elapsed,'due' if elapsed>=days else f'within {days} days',
                          label,url,*screen(url)])
