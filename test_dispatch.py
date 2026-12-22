import unittest
from unittest.mock import patch
import numpy as np
import dispatch as d
from experiments import baseline

class DispatchTests(unittest.TestCase):
    def test_direct(self):
        trace = baseline()
        d.check(trace,None)
        self.assertAlmostEqual(d.TARIFF@trace[:,0],29.99)

    def test_hard_limit(self):
        for cap in (8,9,10,None):
            trace = d.simulate(cap)
            d.check(trace,cap)
            self.assertAlmostEqual(trace[:,0].max(),cap or 12)
            self.assertLess(d.TARIFF@trace[:,0],29.99)

    def test_detect_energy_imbalance(self):
        trace = baseline()
        trace[4,0] += .01
        with self.assertRaises(AssertionError):
            d.check(trace,None)

    def test_no_arbitrage_with_flat_prices(self):
        with patch.object(d,'TARIFF',np.ones(24)):
            trace = d.simulate()
            d.check(trace,None)
            np.testing.assert_allclose(trace[:,0],baseline()[:,0],atol=1e-8)

    def test_uncertain_forecast(self):
        d.check(d.simulate(8,8,.85),8)
        with self.assertRaisesRegex(RuntimeError,'infeasible'):
            d.simulate(8,8,1.15)
        d.check(d.simulate(9,8,1.15),9)

    def test_terminal_and_lookahead(self):
        a = d.first_action(23,[0,0],None,8,.5)
        b = d.first_action(23,[0,0],None,8,1.5)
        np.testing.assert_allclose(a,b)
        self.assertTrue(np.allclose(a[-2:],0))

if __name__ == '__main__':
    unittest.main()
