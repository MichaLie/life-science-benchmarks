"""Verify the displayed Open Problems scores from a saved public release page."""
import argparse
import json
from pathlib import Path

from bs4 import BeautifulSoup

# Names in the release are a method ID plus an optional parameter setting.
CONFIGS = {
    'Logistic regression': ('logistic_regression', None),
    'Seurat TransferData': ('seurat_transferdata', None),
    'scANVI': ('scanvi', None),
    'scANVI + scArches': ('scanvi_scarches', None),
    'scGPT (zero shot)': ('scgpt', 'zero shot'),
    'scGPT (fine-tuned)': ('scgpt', 'fine-tuned'),
    'Geneformer': ('geneformer', None),
}
ATLAS = 'cellxgene_census/immune_cell_atlas'


def parse(html):
    """Read the embedded raw results. Avoid estimating values from the scaled plot."""
    page = BeautifulSoup(html, 'html.parser')
    tables = []
    for element in page.select('[props]'):
        props = json.loads(element['props'])
        if 'results' not in props or 'datasetInfo' not in props:
            continue
        table = []
        for _, record in props['results'][1]:
            row = {key: record[key][1] for key in ('method_name', 'paramset_name', 'dataset_name', 'succeeded')}
            names = [name for _, name in record['metric_names'][1]]
            values = [value for _, value in record['metric_values'][1]]
            if len(set(names)) != len(names):
                raise ValueError('Duplicate metric in raw results')
            row['scores'] = dict(zip(names, values, strict=True))
            table.append(row)
        tables.append(table)
    if not tables or not tables[0] or any(t != tables[0] for t in tables):
        raise ValueError('Missing or inconsistent embedded tables. Inspect the release.')
    return tables[0]


def verify(board, source):
    if board['columns'] != ['Method', 'Accuracy', 'Macro F1'] or 'Immune Cell Atlas' not in board['metric']:
        raise ValueError('Review the dataset and metrics before comparing scores')
    rows = {}
    for r in source:
        if r['dataset_name'] != ATLAS:
            continue
        key = (r['method_name'], r['paramset_name'])
        if key in rows:
            raise ValueError('Duplicate configuration on the Immune Cell Atlas')
        rows[key] = r
    if len(board['rows']) != len(CONFIGS) or {r[0] for r in board['rows']} != set(CONFIGS):
        raise ValueError('Check the set of displayed configurations')
    for name, *shown in board['rows']:
        row = rows.get(CONFIGS[name])
        if row is None:
            raise ValueError('Absent source row for '+name)
        scores = row['scores']
        if row['succeeded'] is True:
            expected = []
            for key in ('accuracy', 'f1_macro'):
                value = scores.get(key)
                if type(value) not in (int, float) or not 0 <= value <= 1:
                    raise ValueError('Invalid '+key+' for '+name)
                expected.append(f'{value:.4f}')
        elif row['succeeded'] is False and not scores:
            expected = ['Missing', 'Missing']
        else:
            raise ValueError('Check run status and raw scores for '+name)
        if shown != expected:
            raise ValueError('Displayed scores differ for '+name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    records = parse(parser.parse_args().release.read_bytes())
    fieldwork = json.loads((Path(__file__).resolve().parents[1]/'data/fieldwork.json').read_text())
    board = next(b for b in fieldwork['boards'] if b['id'] == 'single-cell')
    verify(board, records)
    print(f"Verified {len(board['rows'])} Immune Cell Atlas rows against the public release.")
