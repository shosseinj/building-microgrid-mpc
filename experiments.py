"""Horizon, import limit and forecast sensitivity on a controlled day."""
from pathlib import Path
from itertools import product
import csv
import numpy as np
from dispatch import simulate, check, N, BASE, COOL, COP, TARIFF

ROOT = Path(__file__).resolve().parent
HEADERS = ['hour','grid_kW','chiller_kWth','battery_charge_kW','battery_discharge_kW',
           'cold_charge_kWth','cold_discharge_kWth','battery_kWh','cold_kWhth']

def baseline():
    data = np.zeros((N,8))
    data[:,0] = BASE + COOL/COP
    data[:,1] = COOL
    return data

def main():
    out = ROOT/'results'
    out.mkdir(exist_ok=True)
    traces = {'direct': baseline(), 'cost': simulate(), 'limited': simulate(8)}
    for name, trace in traces.items():
        check(trace,8 if name=='limited' else None)
        np.savetxt(out/(name+'.csv'),np.c_[np.arange(N),trace],fmt='%.6f',
                   comments='',header=','.join(HEADERS),delimiter=',')
    with (out/'sensitivity.csv').open('w',newline='') as fh:
        writer = csv.writer(fh)
        writer.writerow(['horizon_h','cap_kW','future_cooling_multiplier','status',
                         'cost_EUR','peak_kW','import_kWh'])
        for horizon,limit,scale in product([2,4,8,12,24],[None,8,9,10],[.85,1,1.15]):
            keys = [horizon,limit if limit else 'none',scale]
            try:
                trace = simulate(limit,horizon,scale)
            except RuntimeError as exc:
                if 'infeasible' not in str(exc).lower():
                    raise
                writer.writerow(keys+[str(exc).split(':')[0]+' infeasible','','',''])
                continue
            check(trace,limit)
            grid = trace[:,0]
            writer.writerow(keys+['ok']+[f'{v:.4f}' for v in
                                        (TARIFF@grid,grid.max(),grid.sum())])

if __name__ == '__main__':
    main()
