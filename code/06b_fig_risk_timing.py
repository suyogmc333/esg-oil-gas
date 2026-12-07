"""Figure 6 / Appendix Figure A2: growth of $1 for the risk-matching and timing portfolios (run after 06_risk_timing.py)."""
import sys, pickle, numpy as np, pandas as pd, matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.ticker import NullFormatter
sys.path.insert(0, '.')
from config import OUT as _OUT
OUT = str(_OUT) + '/'
for f in fm.findSystemFonts('/usr/share/texmf/fonts/opentype/public/lm'): fm.fontManager.addfont(f)
mpl.rcParams.update({'font.family': 'Latin Modern Roman', 'mathtext.fontset': 'cm', 'font.size': 11, 'axes.edgecolor': '#9a9a9a', 'axes.linewidth': 0.8, 'savefig.dpi': 220})
r = pickle.load(open(OUT + 'risk_timing_results.pkl', 'rb')); P = r['PORTS']; xw = r['xw']
BLUE, GRAY, AMBER, RED, TEAL, INK = '#2c4f9e', '#6e6e6e', '#d97a0f', '#b2182b', '#1b7f79', '#111111'
K = {'A': 'A. All eligible', 'B': 'B. High-ESG', 'C': 'C. All eligible + T-bills (beta-matched to B)', 'D': 'D. All eligible with timing', 'E': 'E. High-ESG with timing'}
STY = {'A': ('A  All eligible', GRAY, '-', 2.0), 'B': ('B  High-ESG', BLUE, '-', 2.4), 'C': ('C  All + T-bills', AMBER, '-', 2.2),
       'D': ('D  All, timed', RED, '-', 2.0), 'E': ('E  High-ESG, timed', TEAL, '-', 2.4)}
allW = [P[v][0] for v in K.values()] + [xw]
YLO, YHI = min(w.min() for w in allW) * 0.92, max(w.max() for w in allW) * 1.12
fig, axes = plt.subplots(1, 2, figsize=(14, 5.8), sharey=True)
for ax, keys, title in [(axes[0], 'ABC', 'Test 1: high-ESG vs the same sector exposure from all companies + T-bills'),
                        (axes[1], 'ABDE', 'Test 2: the same 200-day XLE timing rule applied to both')]:
    ax.plot(xw.index, xw.values, color='#b5b5b5', lw=1.3, ls=(0, (4, 2)), zorder=1)
    ends = [[xw.iloc[-1], xw.iloc[-1], f'XLE  \\${xw.iloc[-1]:.2f}', '#8a8a8a']]
    for k in keys:
        W = P[K[k]][0]; lab, col, ls, lw = STY[k]
        ax.plot(W.index, W.values, color=col, ls=ls, lw=lw, zorder=3); ends.append([W.iloc[-1], W.iloc[-1], f'{lab}  \\${W.iloc[-1]:.2f}', col])
    ends.sort(key=lambda e: e[0])
    for i in range(1, len(ends)):
        if ends[i][1] / ends[i - 1][1] < 1.07: ends[i][1] = ends[i - 1][1] * 1.07
    x_end = W.index[-1]; x_lab = x_end + pd.Timedelta(days=45)
    for v, yv, txt, col in ends:
        ax.plot([x_end, x_end + pd.Timedelta(days=30)], [v, yv], color=col, lw=0.8)
        ax.text(x_lab, yv, txt, color=col, va='center', fontsize=9.4, fontweight='bold')
    ax.set_yscale('log'); ax.yaxis.set_minor_formatter(NullFormatter())
    T = [t for t in [0.5, 0.75, 1, 1.5, 2, 3, 4, 6, 8] if YLO <= t <= YHI]; ax.set_ylim(YLO, YHI)
    ax.set_yticks(T); ax.set_yticklabels([f'{t:g}' for t in T])
    ax.axhline(1, color='#bdbdbd', lw=0.8, ls=':')
    ax.set_xticks([pd.Timestamp(f'{yy}-01-01') for yy in range(2022, 2027)]); ax.xaxis.set_major_formatter(mpl.dates.DateFormatter('%Y'))
    ax.set_xlim(W.index[0], W.index[-1] + pd.Timedelta(days=560)); ax.spines['bottom'].set_bounds(mpl.dates.date2num(W.index[0]), mpl.dates.date2num(W.index[-1]))
    ax.set_title(title, loc='left', fontsize=11.5)
    ax.grid(axis='y', color='#ececec', lw=0.7); ax.set_axisbelow(True)
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
axes[0].set_ylabel(r'Value of \$1 (log scale)')
fig.suptitle('Growth of \\$1, Sep 2021$-$Oct 2026, daily, net of 0.25% trading costs (XLE dashed, no costs)', x=0.01, ha='left', fontsize=12.5)
fig.text(0.01, 0.01, 'Overall Bloomberg ESG score published before each month-end decision; equal weights; trades at the next close.\n'
         'C holds all eligible companies scaled to B\'s estimated XLE beta (252 days), rest in T-bills. Timing: hold equities only when XLE is above its 200-day average.',
         fontsize=8.4, color='#444444')
fig.subplots_adjust(left=0.055, right=0.93, top=0.86, bottom=0.14, wspace=0.22)
fig.savefig(OUT + 'fig_risk_timing.png'); plt.close(fig); print('saved')
