"""Use small invented examples to test the arithmetic and source checks."""
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

import results
from tools import check_latch, check_projection, review


class GraphTests(unittest.TestCase):
    def setUp(self):
        rows=[['A','90.00'],['B','88.00'],['C','83.00'],['D','83.00'],
              ['Gemini 4 Neon','77.00'],['Extra','60.00'],['Open','45.00']]
        date='2026-12-01'
        self.report=dict(publisher='Vals AI',kind='Board',unit='%',published=date,source='t',
                         source_rows=[1,2,3,4,8,11,14],rows=rows)
        self.boards=[dict(id=key,updated=date,checked=date,source=key,rows=[
            [name,str(i),score+'%'] for i,(name,score) in enumerate(rows,1)])
            for key in ['science','investigation']]
        self.data=dict(open_weights={'Open':'url'},boards=self.boards,
                       frontier=[dict(id='terminal-science',reports=[self.report],checked=date)])

    def test_match_names_across_different_positions_and_include_ties(self):
        self.boards[0]['rows'][0][0],self.boards[0]['rows'][-1][0]='Open','A'
        bio,terminal,index=results.model_chart(self.data)
        self.assertEqual([r['name'] for r in bio['rows']],['A','B','C','D','Gemini 4 Neon','Open'])
        self.assertEqual(terminal['rows'][-1]['position'],14)
        self.assertEqual(index['rows'][0]['name'],'Open')
        self.assertEqual(str(index['rows'][0]['score']),'90.00')

    def test_mismatched_selection_dates_precision_and_order(self):
        self.report['published']='2026-12-02'
        with self.assertRaises(ValueError):
            results.model_chart(self.data)
        self.report['published']=self.boards[0]['updated']
        for row in (['Open v2','7','45.00%'],['Open','7','45%'],['Open','5','45.00%'],
                    ['Open','7','95.00%'],['A','7','45.00%']):
            self.boards[0]['rows'][-1]=row
            with self.subTest(row=row), self.assertRaises(ValueError):
                results.model_chart(self.data)


class ReportTests(unittest.TestCase):
    def test_equal_displayed_scores_and_missing(self):
        report=dict(rows=[['X','65'],['Y','65.0'],['Z',None]],unit='points')
        self.assertEqual(results.report_stats(report),dict(leaders=2,gap=0))

    def test_gap_and_single_estimate_error(self):
        report=dict(rows=[['X','75.3'],['Y','74.9']],unit='%',leader_se='4.0')
        stats=results.report_stats(report)
        self.assertEqual(str(stats['gap']),'0.4')
        self.assertEqual(stats['relative'],10)
        for error in ('0','0.3','105'):
            with self.assertRaises(ValueError):
                results.report_stats(dict(report,leader_se=error))

    def test_separate_missing_unsorted_duplicate_and_invalid(self):
        for values in [('76',None,'75'),('0','1'),('101','99'),('1',None),('1','-1')]:
            with self.assertRaises(ValueError):
                results.report_stats(dict(rows=list(zip('XYZ',values)),unit='%',metric='Accuracy'))
        with self.assertRaises(ValueError):
            results.report_stats(dict(rows=[['X','10'],['X','10']],unit='points'))


class LabelProjectionTests(unittest.TestCase):
    def setUp(self):
        self.board = dict(columns=['Method','Accuracy','Macro F1'], metric='Immune Cell Atlas', rows=[])
        self.source = []
        for i, (name, (method, param)) in enumerate(check_projection.CONFIGS.items()):
            values = {} if i == 0 else dict(f1_macro=0, accuracy=0.25)
            self.source.append(dict(method_name=method, paramset_name=param, dataset_name=check_projection.ATLAS,
                                    succeeded=bool(values), scores=values))
            self.board['rows'].append([name, *(['Missing','Missing'] if i == 0 else ['0.2500','0.0000'])])

    def test_missing_is_neither_a_zero_nor_an_absent_row(self):
        check_projection.verify(self.board, self.source)
        self.board['rows'][0][1:] = ['0.0000','0.0000']
        with self.assertRaisesRegex(ValueError, 'Displayed scores'):
            check_projection.verify(self.board, self.source)
        with self.assertRaisesRegex(ValueError, 'Absent source row'):
            check_projection.verify(self.board, self.source[1:])

    def test_reject_another_dataset_or_ambiguous_settings(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate configuration'):
            check_projection.verify(self.board, self.source + [self.source[0]])
        self.source[1]['dataset_name'] = 'another-dataset'
        with self.assertRaisesRegex(ValueError, 'Absent source row'):
            check_projection.verify(self.board, self.source)

    def test_metrics_are_selected_by_name(self):
        self.source[1]['scores'] = dict(f1_weighted=0, accuracy=0.25)
        with self.assertRaisesRegex(ValueError, 'Invalid f1_macro'):
            check_projection.verify(self.board, self.source)
        with self.assertRaisesRegex(ValueError, 'Missing or inconsistent'):
            check_projection.parse('<html></html>')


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
