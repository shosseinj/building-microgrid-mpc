"""Regression checks for the study's published CSV tables."""
import csv
from pathlib import Path
import unittest


def table(name):
    with (Path(__file__).parent / "results" / (name+".csv")).open(newline="") as stream:
        return list(csv.DictReader(stream))


class ReportedResults(unittest.TestCase):

    def test_price_of_peak_limit(self):
        rows = table('sensitivity')
        self.assertEqual(len(rows), 60)
        cases = {r['cap_kW']: r for r in rows if int(r['horizon_h']) == 8
                 and float(r['future_cooling_multiplier']) == 1}
        self.assertEqual(float(cases['8']['peak_kW']), 8)
        self.assertEqual(float(cases['none']['peak_kW']), 12)
        self.assertAlmostEqual(float(cases['8']['cost_EUR']) -
                               float(cases['none']['cost_EUR']), .8243, places=4)
