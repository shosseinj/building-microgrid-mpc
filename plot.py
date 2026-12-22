"""Render the three reference dispatch trajectories from the saved traces."""
import numpy as np
import matplotlib.pyplot as plt
from experiments import ROOT
from dispatch import TARIFF

def main():
    plt.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'grid','font.size':10})
    fig,(ax,price) = plt.subplots(2,1,figsize=(9,4.6),height_ratios=(3,1),sharex=True)
    fig.subplots_adjust(left=.092,right=.974,bottom=.14,top=.81,hspace=.23)
    for stem,label,col in [('direct','Direct cooling','#677487'),('cost','Cost MPC','#C65B28'),
                           ('limited','MPC with 8 kW import limit','#007871')]:
        grid = np.loadtxt(ROOT/'results'/f'{stem}.csv',delimiter=',',skiprows=1)[:,1]
        ax.stairs(grid,baseline=None,label=label,color=col,lw=2.3)
    ax.set(ylabel='Grid import (kW)',ylim=(0,13),yticks=[0,4,8,12])
    ax.legend(loc='lower left',bbox_to_anchor=(-.016,1.02),ncol=3,frameon=False)
    price.bar(np.arange(24)+.5,TARIFF,width=.9,color='#415570')
    price.set(ylabel='€/kWh',xlabel='Hour of synthetic day',xlim=(0,24),xticks=np.arange(0,25,2))
    for panel in (ax,price):
        panel.spines[['top','left','right']].set_visible(False)
        panel.grid(axis='y',color='#dde4e9')
        panel.set_axisbelow(True)
        panel.tick_params(length=0,pad=6)
    fig.savefig(ROOT/'results'/'dispatch.svg',metadata={'Date':None})

if __name__ == '__main__':
    main()
