"""Produce a local review queue. Never modifies the catalogue or publishes anything."""
import argparse
import csv
from datetime import date
import json
from pathlib import Path
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

DATA = Path(__file__).resolve().parents[1] / 'data'


def request(url, metadata=False):
    req = Request(url, headers={'User-Agent': 'LifeScienceBenchmarks/0.1 (catalogue maintenance)'})
    with urlopen(req, timeout=12) as res:
        return json.load(res) if metadata else str(res.status)


def registry_notices(doi):
    """A DOI absent from Crossref may belong to DataCite, including Zenodo deposits."""
    try:
        record = request('https://api.crossref.org/works/' + doi, True)['message']
    except HTTPError as exc:
        if exc.code != 404:
            raise
        record = request('https://api.datacite.org/dois/' + doi, True)['data']['attributes']
        flags = {'DataCite': record['relatedIdentifiers']} if record.get('relatedIdentifiers') else {}
    else:
        flags = {key: record[key] for key in ('update-to','updated-by','relation') if record.get(key)}
    return json.dumps(flags, ensure_ascii=False) if flags else 'no update relation returned, check live record'


def screen(url):
    try:
        status = request(url)
    except HTTPError as exc:
        status = f'HTTP {exc.code}'
    except Exception as exc:
        status = type(exc).__name__
    notices = 'check publisher or organiser'
    if url.startswith('https://doi.org/'):
        time.sleep(1)
        try:
            notices = registry_notices(url.removeprefix('https://doi.org/'))
        except Exception as exc:
            notices = f'registry lookup incomplete, check manually ({type(exc).__name__})'
    return status, notices


def sources():
    catalogue = json.loads((DATA / 'catalog.json').read_text())
    for r in catalogue['records']:
        links = [(s['role'], s['url']) for s in r['sources']]
        yield r['slug'], r['review'], r['reviewed'], 90, links
    fieldwork = json.loads((DATA / 'fieldwork.json').read_text())
    for kind, days in [('boards', 7), ('access', 90)]:
        for r in fieldwork[kind]:
            links = [('Results', r['source']), *r.get('evidence', [])] if kind == 'boards' else r['links']
            yield r['id'], kind, r['checked'], days, links
    for topic in fieldwork['frontier']:
        for report in topic['reports']:
            links = [(report['publisher'], report['source']), *report['evidence']]
            yield topic['id'], 'frontier', topic['checked'], 7, links
        if topic['id']=='terminal-science':
            yield 'open-weights', 'model cards', topic['checked'], 7, list(fieldwork['open_weights'].items())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--as-of', type=date.fromisoformat, default=date.today())
    parser.add_argument('--online', action='store_true', help='Check public links and look up DOI relations in Crossref and DataCite.')
    args = parser.parse_args()
    cache = {}
    out = csv.writer(sys.stdout)
    out.writerow(['as_of','record','review_state','days_since_check','review_due','role','url','http','metadata_screen'])
    for key, state, checked, days, links in sources():
        elapsed = (args.as_of - date.fromisoformat(checked)).days
        for label, url in links:
            if url not in cache:
                cache[url] = screen(url) if args.online else ('offline', 'unchecked')
            out.writerow([args.as_of, key, state, elapsed, 'due' if elapsed >= days else f'within {days} days',
                          label, url, *cache[url]])


if __name__ == '__main__':
    main()
