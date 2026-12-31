"""Exercise update failures on copies. No intentional error touches the real data."""
import copy
import json
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from jsonschema import ValidationError

import audit
import build
import directory


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.catalog, self.fw, self.specs, self.vocab = [
            audit.read(build.DATA / filename) for filename in
            ('catalog.json','fieldwork.json','projects.json','edam.json')]
        self.form = audit.read(audit.REVIEWS / '2026-12-12-01.json')

    def check(self,report=False):
        return audit.check(self.catalog,self.fw,self.specs,self.vocab,report)

    def test_existing_inputs_are_accounted_for(self):
        self.assertEqual(self.check(True),{})

    def test_frontier_reports_have_their_own_review(self):
        topic=self.fw['frontier'][0]
        topic['reports'][-1]['rows'][0][1]='99.9'
        self.assertEqual(set(self.check(True)),{'frontier/'+topic['id'],'page/frontier'})
        with self.assertRaisesRegex(ValueError,'frontier/'):
            self.check()

    def test_changed_score_reopens_snapshot_and_project(self):
        b=next(b for b in self.fw['boards'] if b['id']=='long')
        b['rows'][0][-1]='changed number'
        self.assertEqual(set(self.check(True)),{'board/long','project/scbench-long'})
        with self.assertRaisesRegex(ValueError,'board/long'):
            self.check()

    def test_graph_requires_review_of_its_sources(self):
        self.fw['open_weights']['Example']='https://example.org/model'
        self.assertEqual(set(self.check(True)),{'models/open-weights','page/frontier'})
        next(b for b in self.fw['boards'] if b['id']=='science')['rows'][0][-1]='changed number'
        self.assertEqual(set(self.check(True)),{'models/open-weights','page/frontier','board/science','project/vals-science'})

    def test_paired_methods_link_requires_one_matching_source(self):
        side=next(s for pair in self.catalog['comparisons'] for s in pair['sides'] if s.get('methods_link'))
        entry=next(r for r in self.catalog['records'] if r['slug']==side['record'])
        sources=entry['sources']
        method=next(s for s in sources if s['role']=='Scoring methods')
        sources.remove(method)
        with self.assertRaisesRegex(AssertionError,side['record']):
            build.validate(self.catalog)
        sources.extend([method,dict(method,url='https://example.org/another-method')])
        with self.assertRaisesRegex(AssertionError,side['record']):
            build.validate(self.catalog)

    def test_changed_reading_invalidates_pair_and_project(self):
        entry=next(r for r in self.catalog['records'] if r['slug']=='virtual-cell-2025')
        entry['limit']+=' Changed interpretation.'
        self.assertTrue({'reading/virtual-cell-2025','project/virtual-cell','pair/cell-lines'}<=self.check(True).keys())

    def test_new_route_requires_evidence_and_current_digest(self):
        route=copy.deepcopy(self.fw['access'][0])
        route.update(id='example-only',identifier='urn:uuid:ad416598-458e-4e75-930b-a1f98f5b2ced')
        self.fw['access'].append(route)
        self.specs.append(dict(slug='example-only',since=self.catalog['version'],tests=['example-only'],
                               domain='Bioinformatics',topic='topic_0091'))
        pending=self.check(True)
        self.assertEqual(set(pending),{'project/example-only','route/example-only'})
        with self.assertRaisesRegex(ValueError,'Unreviewed'):
            self.check()
        # A simulated review, created and discarded inside a temporary directory.
        with TemporaryDirectory() as tmp:
            for src in audit.REVIEWS.glob('*.json'):
                (Path(tmp)/src.name).write_bytes(src.read_bytes())
            with patch.object(audit,'REVIEWS',Path(tmp)):
                form=dict(self.form,version=self.catalog['version'],date=self.catalog['modified'],records=pending)
                dest=Path(tmp)/(form['date']+'-99.json')
                self.assertFalse(dest.exists())
                dest.write_text(json.dumps(form))
                with self.assertRaisesRegex(ValueError,'locator'):
                    self.check()
                for r in pending.values():
                    r['locator']='Simulated source section for this test only'
                dest.write_text(json.dumps(form))
                self.assertEqual(self.check(True),{})
                route['scope']+=' Changed.'
                self.assertEqual(set(self.check(True)),set(pending))

    def test_deletion_and_uuid_change_rejected(self):
        self.specs.pop()
        with self.assertRaisesRegex(ValueError,'deletion'):
            self.check()
        self.specs=audit.read(build.DATA/'projects.json')
        self.fw['access'][0]['identifier']='urn:uuid:ad416598-458e-4e75-930b-a1f98f5b2ced'
        with self.assertRaisesRegex(ValueError,'UUID drift'):
            self.check()

    def test_domain_claim_needs_human_record(self):
        history=self.check()
        entry=self.catalog['records'][0]
        entry['review']='Domain reviewed'
        key='reading/'+entry['slug']
        current=audit.inventory(self.catalog,self.fw,self.specs,build.ROOT/'templates',self.vocab)
        history[key]={**current[key],'role':'AI editorial'}
        with self.assertRaisesRegex(ValueError,'Missing domain review'):
            audit.outstanding(current,history,self.catalog)

    def test_review_form_cannot_be_incomplete_or_self_endorsed(self):
        for update in [dict(decision='pending'),dict(checks={}),dict(reviewer='TODO'),
                       dict(date='2999-01-01'),dict(role='Independent domain review',reviewer=self.form['author'])]:
            with self.subTest(update=update),self.assertRaises(ValueError):
                audit.review({},dict(self.form,**update),self.catalog['modified'],self.catalog['version'])

    def test_missing_source_and_duplicate_label_rejected(self):
        self.catalog['records'][0]['sources']=[]
        with self.assertRaises(ValidationError):
            build.validate(self.catalog)
        links=self.fw['access'][0]['links']
        links.append(links[0])
        with self.assertRaises(AssertionError):
            build.validate_fieldwork(self.catalog,self.fw)

    def test_ambiguous_topic_and_invalid_label_rejected(self):
        for spec in [dict(slug='invalid'),dict(slug='invalid',topic='topic_9999'),
                     dict(slug='invalid',topic='topic_0121',unmapped='Out of scope')]:
            with self.assertRaises(ValueError):
                directory.mapping(spec,[],self.vocab)
        r=self.catalog['records'][0]
        r['edam']['label']='An incorrect label'
        with self.assertRaisesRegex(ValueError,'label mismatch'):
            directory.mapping({'slug':'invalid','editions':[r['slug']]},[r],self.vocab)

    def test_task_descriptions_required_and_reviewed(self):
        index=audit.read(build.OUT/'index.json')
        row=index['projects'][0]
        row.pop('task')
        with self.assertRaises(ValidationError):
            build.validate_index(index)
        spec=self.specs[0]
        spec['task']='A different description of the same benchmark.'
        pending=audit.check(self.catalog,self.fw,self.specs,self.vocab,report=True)
        self.assertEqual(set(pending),{'project/'+spec['slug']})

    def test_index_schema_rejects_unexplained_omission_and_duplicates(self):
        index=audit.read(build.OUT/'index.json')
        row=index['projects'][0]
        row.update(edam_uris=[],edam_labels=[],edam_note='')
        with self.assertRaises(ValidationError):
            build.validate_index(index)
        row['edam_note']='A deliberately broad assessment.'
        row['sources'].append(row['sources'][0])
        with self.assertRaises(ValidationError):
            build.validate_index(index)

    def test_private_artifacts_stay_out_of_git(self):
        audit.check_tracked_paths(['workshop/paired-readings.pdf', 'data/projects.json'])
        for name in ['notes/Journal.PDF','fulltext/readme.md','.env.local','private/note.md','user.env']:
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'outside Git'):
                audit.check_tracked_paths([name])

    def test_duplicate_json_key_rejected(self):
        with self.assertRaisesRegex(ValueError,'Repeated JSON key'):
            json.loads('{"score":1,"score":2}',object_pairs_hook=audit.unique_pairs)
