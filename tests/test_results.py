"""Use small invented examples to test the arithmetic and source checks."""
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import results
from tools import check_latch, review


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.board = {
            'updated':'2026-12-01',
            'rows':[['A · Pi','2/3','75.0%'], ['B · Pi','3/3','50.0%']],
            'coverage_check':{
                'excluded':'Third', 'total_weight':6, 'excluded_weight':2,
                'inputs':{'A · Pi':{'overall':75,'excluded_score':None},
                          'B · Pi':{'overall':50,'excluded_score':0}}
            }
        }
        self.export = {
            'resultVersion':'v1', 'dataUpdatedAt':self.board['updated'],
            'benchmarks':[dict(id=k, label=k, assessment='capabilities', excludeFromOverall=False,
                               weight=1, overallWeightEvaluationCount=w)
                          for k,w in [('First',1),('Second',3),('Third',2)]],
            'capabilitiesLeaderboard':[
                dict(model='A', harness='Pi', modelVariant=None, overallScorePct=75,
                     scores={'First':0,'Second':100}, benchmarkCoverage='2/3', missingBenchmarks=['Third']),
                dict(model='B', harness='Pi', modelVariant=None, overallScorePct=50,
                     scores={'First':0,'Second':100,'Third':0}, benchmarkCoverage='3/3', missingBenchmarks=[])]
        }

    def test_zero_and_missing_have_different_denominators(self):
        check_latch.verify(self.board, self.export)
        self.assertEqual(results.shared_scores(self.board), {
            'count':2, 'weight':4, 'rows':[['A · Pi','75.0%','75.0%'], ['B · Pi','50.0%','75.0%']]})

    def test_same_count_different_missing_component(self):
        row = self.export['capabilitiesLeaderboard'][0]
        row.update(scores={'Third':0,'Second':100}, missingBenchmarks=['First'])
        with self.assertRaisesRegex(ValueError, 'missing benchmarks'):
            check_latch.verify(self.board, self.export)

    def test_recompute_from_components_and_check_source_date(self):
        self.export['capabilitiesLeaderboard'][1]['scores']['First'] = 1
        with self.assertRaisesRegex(ValueError, 'Component scores'):
            check_latch.verify(self.board, self.export)
        self.export['dataUpdatedAt'] = '2026-12-02'
        with self.assertRaisesRegex(ValueError, 'data date'):
            check_latch.verify(self.board, self.export)

    def test_bad_weight_stale_score_and_wrong_coverage(self):
        self.board['coverage_check']['excluded_weight'] = 6
        with self.assertRaisesRegex(ValueError, 'weight'):
            results.shared_scores(self.board)
        self.board['coverage_check']['excluded_weight'] = 2
        for invalid in [['B · Pi','3/3','50.1%'], ['B · Pi','2/3','50.0%'], ['C · Pi','3/3','50.0%']]:
            self.board['rows'][1] = invalid
            with self.subTest(row=invalid), self.assertRaises(ValueError):
                results.shared_scores(self.board)


class PairTests(unittest.TestCase):
    def setUp(self):
        self.science = dict(id='science',updated='2026-12-01',rows=[['A','80%'],['B','70%']])
        self.bio = dict(id='investigation',updated='2026-12-01',rows=[['B','2m','90%'],['A','3m','85%']])

    def test_reversal_requires_both_leaders_and_matching_dates(self):
        self.assertEqual(results.vals_pair(self.science, self.bio),[['A','80%','85%'],['B','70%','90%']])
        for change in [dict(updated=None), dict(updated='2026-12-02'), dict(rows=[['B','90%']]),
                       dict(rows=[['B','90%'],['A','90.0%']]), dict(rows=[['A','90%'],['B','85%']])]:
            with self.subTest(change=change):
                self.assertEqual(results.vals_pair(self.science, {**self.bio, **change}), [])

    def test_duplicate_or_unsorted_rows_are_not_leaders(self):
        for row in [['A','85%'],['B','81%'],['B','missing']]:
            self.science['rows'][1] = row
            with self.subTest(row=row), self.assertRaises(ValueError):
                results.vals_pair(self.science, self.bio)


class RegistryTests(unittest.TestCase):
    @patch('tools.review.request')
    def test_datacite_after_crossref_miss(self, request):
        attributes = {'relatedIdentifiers':[{'relationType':'HasVersion','relatedIdentifier':'10.0000/example'}]}
        request.side_effect = [HTTPError('url',404,'missing',{},None), {'data':{'attributes':attributes}}]
        self.assertIn('HasVersion', review.registry_notices('10.0000/source'))
        request.assert_called_with('https://api.datacite.org/dois/10.0000/source', True)

    @patch('tools.review.request')
    def test_crossref_outage_is_not_a_missing_record(self, request):
        request.side_effect = HTTPError('url',503,'unavailable',{},None)
        with self.assertRaises(HTTPError):
            review.registry_notices('10.0000/source')
        request.assert_called_once()
