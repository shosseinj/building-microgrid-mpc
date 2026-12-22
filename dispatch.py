"""Cooling and storage dispatch for a synthetic 24-hour building load.

Run with Python 3.10+ after installing numpy and scipy. No external data.
Each hourly solve uses the next eight samples (or the remaining day) and
applies just the first action. The synthetic forecast matches demand exactly.
All scenarios meet the same cooling demand. No export or unmet load is allowed.

This is a small methods example. A field study would need measured data,
an identified building model, uncertain forecasts and equipment constraints.
"""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import linprog

# Hourly power in kW or kW of cooling. Each interval lasts one hour.
BASE = np.array([2]*7+[3,4,4,4,4,4,4,4,4,4,4,4,3,3,3,2,2], float)
COOL = np.array([0]*6+[3,6,9,12,15,15,15,18,18,18,15,12,9,6,3,0,0,0], float)
# Hourly prices in EUR per kWh. A lower morning price encourages charging.
TARIFF = np.array([.12,.12,.12,.12,.12,.11,.10,.09,.17,.18,.19,.20,
                   .21,.22,.30,.32,.34,.33,.31,.29,.20,.19,.18,.17])
COP = 3.0
CHILLER_MAX = 24.0  # kW of cooling
HORIZON = 8
GRID_LIMIT = 8.0

@dataclass(frozen=True)
class Store:
    capacity: float  # kWh in the store's energy domain
    power: float     # kW at each port
    eta: float       # one-way efficiency, both directions

BATTERY = Store(8, 4, .95)
COLD = Store(18, 9, .95)
N = len(BASE)
assert len(COOL) == len(TARIFF) == N

def first_action(t, state, limit, horizon=HORIZON, forecast_scale=1.0):
    """Solve the linear dispatch problem starting with observed storage levels."""
    n = min(horizon, N-t)
    # Decision variables per hour: grid, chiller thermal output, battery charge,
    # battery discharge, cold charge, cold discharge, battery and cold levels.
    grid, chiller, bc, bd, cc, cd, b, c = range(8)
    obj = np.zeros((n, 8))
    obj[:, grid] = TARIFF[t:t+n]
    eq = np.zeros((4*n, n, 8))
    rhs = np.zeros(4*n)
    bounds = []
    for k in range(n):
        r = 4*k
        eq[r,k,[grid,chiller,bc,bd]] = [1,-1/COP,-1,1]
        rhs[r] = BASE[t+k]
        eq[r+1,k,[chiller,cc,cd]] = [1,-1,1]
        rhs[r+1] = COOL[t+k] * (forecast_scale if k else 1.0)
        for j,(store,charge,discharge,level) in enumerate(
            [(BATTERY,bc,bd,b),(COLD,cc,cd,c)]
        ):
            row = r+2+j
            eq[row,k,[level,charge,discharge]] = [1,-store.eta,1/store.eta]
            if k:
                eq[row,k-1,level] = -1
            else:
                rhs[row] = state[j]
        # Equal end-of-day levels for a fair daily cost comparison.
        terminal = (t+k == N-1)
        bounds.extend([(0,limit),(0,CHILLER_MAX)] + [(0,BATTERY.power)]*2
                      + [(0,COLD.power)]*2 + [(0,0 if terminal else s.capacity)
                                               for s in (BATTERY,COLD)])
    result = linprog(obj.ravel(), A_eq=eq.reshape(4*n,-1), b_eq=rhs,
                     bounds=bounds, method='highs')
    if not result.success:
        raise RuntimeError(f'Hour {t}: {result.message}')
    return result.x[:8]

def simulate(limit=None, horizon=HORIZON, forecast_scale=1.0):
    """Observe current demand exactly and perturb only future cooling forecasts."""
    if horizon < 1 or forecast_scale <= 0:
        raise ValueError("Horizon and forecast scale must be positive")
    trace = np.zeros((N,8))
    state = [0.0,0.0]
    for t in range(N):
        trace[t] = first_action(t,state,limit,horizon,forecast_scale)
        state = trace[t,6:]
    return trace

def check(trace,limit):
    """Independently check all implemented actions, including energy conservation."""
    grid,chiller,bc,bd,cc,cd,b,c = trace.T
    tol = 1e-7
    assert np.min(trace) >= -tol and np.max(chiller) <= CHILLER_MAX+tol
    if limit is not None:
        assert max(grid) <= limit+tol
    np.testing.assert_allclose(grid,BASE+chiller/COP+bc-bd,atol=tol,rtol=0)
    np.testing.assert_allclose(chiller+cd-cc,COOL,atol=tol,rtol=0)
    for s,x,y,z in [(BATTERY,bc,bd,b),(COLD,cc,cd,c)]:
        assert max(x) <= s.power+tol and max(y) <= s.power+tol
        assert max(z) <= s.capacity+tol and abs(z[-1]) <= tol
        assert np.max(np.minimum(x,y)) <= tol
        np.testing.assert_allclose(np.diff(np.r_[0,z]),s.eta*x-y/s.eta,atol=tol,rtol=0)

def main():
    direct = np.zeros((N,8))
    direct[:,0] = BASE + COOL/COP
    direct[:,1] = COOL
    print(f"{'Synthetic day':26s}{'EUR':>10s}{'Peak kW':>12s}{'Grid kWh':>12s}")
    for name,trace,limit in [('Direct cooling',direct,None),
                             ('Cost MPC',simulate(),None),
                             ('MPC with import limit',simulate(GRID_LIMIT),GRID_LIMIT)]:
        check(trace,limit)
        g = trace[:,0]
        print(f'{name:26s}{TARIFF@g:10.2f}{g.max():12.2f}{g.sum():12.2f}')

if __name__ == '__main__':
    main()
