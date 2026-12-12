"""Verify the selected topic labels against the exact release file, offline."""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def verify(path, vocab):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != vocab['sha256']:
        raise ValueError('Different EDAM release or file. Check the asset checksum before parsing.')
    root = ET.fromstring(raw)
    if root.findtext('{*}Ontology/{*}versionInfo') != vocab['version']:
        raise ValueError('EDAM version mismatch')
    terms = {}
    for element in root.findall('{*}Class'):
        uri = element.get('{http://www.w3.org/1999/02/22-rdf-syntax-ns#}about','')
        if uri.startswith('http://edamontology.org/topic_') and element.findtext('{*}deprecated') not in ('true','1'):
            terms[uri.rsplit('/',1)[1]] = element.findtext('{*}label')
    for key,label in vocab['topics'].items():
        if terms.get(key)!=label:
            raise ValueError(f'{key}: absent, obsolete or incorrect label. Check {vocab["source"]}')
    print(f"Verified {len(vocab['topics'])} current labels against EDAM {vocab['version']} · {vocab['sha256']}")


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('owl',type=Path)
    verify(cli.parse_args().owl,json.loads((ROOT/'data/edam.json').read_text()))
