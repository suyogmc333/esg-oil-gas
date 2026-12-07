"""Step 16: draw the figures from the panel and the output tables (run after every other step).
Writes output/figures/fig1.png ... fig9.png and figA1.png, figA3.png, figA4.png, figA5.png
(Figure 6 and Appendix Figure A2 are drawn by 06b_fig_risk_timing.py.)
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, NullFormatter
from config import OUT, MIN_FIRMS
from lib import load, run, halves, eligible

P = load()
M, pit, rf = P['months'], P['pit'], P['rf']
FIG = OUT / 'figures'; FIG.mkdir(exist_ok=True)
plt.rcParams.update({'font.family': 'serif', 'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': '#e6e6e6', 'grid.linewidth': 0.6, 'savefig.dpi': 200, 'savefig.bbox': 'tight'})
NAVY, RED, GREY, GOLD, TEAL = '#1f3a68', '#b2182b', '#7a7a7a', '#c69214', '#1b7f79'
ts = lambda idx: pd.PeriodIndex(idx, freq='M').to_timestamp(how='end')
net = pd.read_csv(OUT / 'portfolio_returns.csv', index_col=0); net.index = pd.PeriodIndex(net.index, freq='M')
SHADE = [('2020-02', '2020-05'), ('2022-03', '2022-12')]


def shade(ax):
    for a, b in SHADE:
        ax.axvspan(pd.Period(a, 'M').to_timestamp(), pd.Period(b, 'M').to_timestamp(how='end'), color='#f1f1f1', zorder=0, lw=0)


def logy(ax):
    ax.set_yscale('log'); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}')); ax.yaxis.set_minor_formatter(NullFormatter())


def growth(r):
    return (1 + r.fillna(0)).cumprod()


def forest(ax, labels, est, lo, hi, colors=None, xlabel='% a year'):
    y = np.arange(len(labels))[::-1]
    for i, (e, l, h) in enumerate(zip(est, lo, hi)):
        c = colors[i] if colors else NAVY
        ax.plot([l, h], [y[i], y[i]], color=c, lw=1.6); ax.plot(e, y[i], 'o', color=c, ms=5)
    ax.axvline(0, color='black', lw=0.8); ax.set_yticks(y); ax.set_yticklabels(labels); ax.set_xlabel(xlabel); ax.grid(axis='y', visible=False)


# ---- Figure 1: data diagnostics ---------------------------------------------------------------------------
fig, ax = plt.subplots(2, 2, figsize=(9, 6))
a = ax[0, 0]; shade(a)
a.plot(ts(M), growth(net['All eligible, equal weight']), color=NAVY, label='Eligible companies, equal weight (net)')
a.plot(ts(M), growth(net['XLE']), color=GREY, label='XLE'); logy(a); a.set_title('(a) Growth of $1', loc='left'); a.legend(frameon=False)
a = ax[0, 1]; shade(a); c = P['crack'].reindex(M)
a.plot(ts(M), c, color=GOLD); a.set_title('(b) 3-2-1 crack spread, USD per barrel', loc='left')
a = ax[1, 0]; shade(a)
listed = P['ret'].reindex(M).notna(); sc = pit['ESG'].reindex(M).where(listed)
a.fill_between(ts(M), sc.quantile(.25, axis=1), sc.quantile(.75, axis=1), color=NAVY, alpha=.2, lw=0)
a.plot(ts(M), sc.median(axis=1), color=NAVY); a.axvline(pd.Timestamp('2020-08-11'), color=RED, lw=1, ls='--')
a.text(pd.Timestamp('2020-09-01'), a.get_ylim()[1] * 0.98, 'Bloomberg launch', color=RED, va='top', fontsize=8)
a.set_title('(c) Published ESG score: median and middle half', loc='left')
a = ax[1, 1]
n_ret = listed.sum(axis=1); n_sc = (listed & pit['ESG'].shift(1).reindex(M).notna()).sum(axis=1)
n_el = pd.Series({t: len(eligible(P, t, pit['ESG'])) for t in M})
for s, lab, col in [(n_ret, 'With a return', GREY), (n_sc, 'With a published score', GOLD), (n_el, 'Eligible', NAVY)]:
    a.step(ts(M), s.values, where='mid', color=col, label=lab)
a.set_title('(d) Number of companies', loc='left'); a.legend(frameon=False)
fig.tight_layout(); fig.savefig(FIG / 'fig1.png'); plt.close(fig)

# ---- Figure 2: when the scores were known; revisions ---------------------------------------------------------
fy = pd.read_csv(OUT / 'fig2_fy_in_force.csv', index_col=0).iloc[:, 0]; fy.index = pd.PeriodIndex(fy.index, freq='M')
rv = pd.read_csv(OUT / 'fig2_revisions.csv')
fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
ax[0].step(ts(fy.index), fy.values, where='post', color=NAVY); ax[0].set_title('(a) Fiscal year behind the published score', loc='left')
ax[1].bar(rv.fiscal_year.astype(str), rv.mean_change, color=NAVY); ax[1].axhline(0, color='black', lw=.8)
ax[1].set_title('(b) Recalculated minus first-published score', loc='left')
fig.tight_layout(); fig.savefig(FIG / 'fig2.png'); plt.close(fig)

# ---- Figure 3: growth of $1 -----------------------------------------------------------------------------------
vw = {k: run(P, M, lambda t, s=s: halves(P, pit['ESG'], t, s), weight='mv').net for k, s in [('High-ESG', 'high'), ('Low-ESG', 'low')]}
fig, ax = plt.subplots(figsize=(7, 3.8)); shade(ax)
for k, col in [('High-ESG', NAVY), ('Low-ESG', RED), ('All eligible, equal weight', GREY)]:
    ax.plot(ts(M), growth(net[k]), color=col, label=k)
for k, col in [('High-ESG', NAVY), ('Low-ESG', RED)]:
    ax.plot(ts(M), growth(vw[k]), color=col, ls='--', lw=1, label=f'{k}, by size')
ax.plot(ts(M), growth(net['All eligible, by size']), color=GREY, ls='--', lw=1, label='All eligible, by size')
ax.plot(ts(M), growth(net['XLE']), color=GOLD, label='XLE')
logy(ax); ax.legend(frameon=False, ncol=2, fontsize=8); ax.set_ylabel('Growth of $1 (log scale)')
fig.tight_layout(); fig.savefig(FIG / 'fig3.png'); plt.close(fig)

# ---- Figure 4: net return against the same companies held without a screen ----------------------------------------
t7 = pd.read_csv(OUT / 'table7_vs_unscreened_and_xle.csv').dropna(subset=['vs_unscreened'])
parse = lambda s: [float(x) for x in s.replace('(', '').replace(')', '').replace(',', '').split()]
labs, est, lo, hi, cols = [], [], [], [], []
for r in t7.itertuples():
    e, l, h = parse(r.vs_unscreened); labs.append(r.portfolio); est.append(e); lo.append(l); hi.append(h); cols.append(NAVY)
for f, names in [('tableA14_business_mix_valuation.csv', ['Refining-heavy half', 'Refining timing (6-month crack spread rule)', 'Cheaper half on EV/EBITDA within business type']),
                 ('tableA15_capital_discipline.csv', ['Score, all firms'])]:
    if (OUT / f).exists():
        d = pd.read_csv(OUT / f); key = d.columns[0]
        for n in names:
            r = d[d[key] == n].iloc[0]
            labs.append(n if n != 'Score, all firms' else 'Capital discipline (wider sample)'); est.append(r.difference); lo.append(r.lo); hi.append(r.hi); cols.append(GREY)
fig, ax = plt.subplots(figsize=(7, 4)); forest(ax, labs, est, lo, hi, cols)
fig.tight_layout(); fig.savefig(FIG / 'fig4.png'); plt.close(fig)

# ---- Figure 5: the low-governance gap as controls are added -------------------------------------------------------
t9 = pd.read_csv(OUT / 'table9_lowg_checks.csv'); t9 = t9[t9.part.str.startswith('A')]
fig, ax = plt.subplots(figsize=(7, 2.8)); forest(ax, list(t9.check), t9.full.astype(float), t9.lo, t9.hi)
fig.tight_layout(); fig.savefig(FIG / 'fig5.png'); plt.close(fig)

# ---- Figure 7: size checks ------------------------------------------------------------------------------------------
f7 = pd.read_csv(OUT / 'fig7_size_checks.csv')
fig, axs = plt.subplots(1, 3, figsize=(10, 2.8), sharey=True)
for a, g in zip(axs, ['Smaller', 'Larger', 'Difference']):
    d = f7[f7.group == g]
    forest(a, list(d.check), d['mean'], d.lo, d.hi, [RED if i == 0 else NAVY for i in range(len(d))]); a.set_title(g, loc='left')
fig.tight_layout(); fig.savefig(FIG / 'fig7.png'); plt.close(fig)

# ---- Figure 8: business mix -----------------------------------------------------------------------------------------
if (OUT / 'fig8_refining_gap.csv').exists():
    f8 = pd.read_csv(OUT / 'fig8_refining_gap.csv', index_col=0); f8.index = pd.PeriodIndex(f8.index, freq='M')
    fig, ax = plt.subplots(2, 1, figsize=(7, 5), sharex=True)
    ax[0].plot(ts(f8.index), f8.crack_spread, color=GOLD); ax[0].set_title('(a) 3-2-1 refining margin, USD per barrel', loc='left')
    ax[1].plot(ts(f8.index), 100 * f8.trailing_12m_gap, color=NAVY); ax[1].axhline(0, color='black', lw=.8)
    for a_, b_, lab in [('2019-01', '2021-12', '2019-2021'), ('2022-01', '2026-10', '2022-Oct 2026')]:
        m = f8.loc[a_:b_, 'heavy_minus_light_gross'].mean() * 1200
        ax[1].hlines(m, pd.Period(a_, 'M').to_timestamp(), pd.Period(b_, 'M').to_timestamp(how='end'), color=RED, ls='--')
        ax[1].text(pd.Period(a_, 'M').to_timestamp(), 55, f' {lab}: average {m:+.1f}% a year', color=RED, va='bottom', fontsize=8)
    ax[1].set_title('(b) Refining-heavy minus refining-light, trailing 12 months, %', loc='left')
    fig.tight_layout(); fig.savefig(FIG / 'fig8.png'); plt.close(fig)

# ---- Figure 9: the original sample against the wider index sample and two funds ---------------------------------
if (OUT / 'fig9_series.csv').exists():
    f9 = pd.read_csv(OUT / 'fig9_series.csv', index_col=0); f9.index = pd.PeriodIndex(f9.index, freq='M')
    keep = ['Original 33 companies', 'All index companies', 'Index companies outside the original sample', 'XLE', 'XOP']
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6), gridspec_kw={'width_ratios': [1.6, 1]})
    for k, col in zip(keep, [NAVY, GREY, RED, GOLD, TEAL]):
        ax[0].plot(ts(f9.index), growth(f9[k]), color=col, label=k)
    ax[0].legend(frameon=False, fontsize=8); ax[0].set_title('(a) Growth of $1', loc='left')
    cagr = [100 * ((1 + f9[k]).prod() ** (12 / f9[k].notna().sum()) - 1) for k in keep]
    ax[1].barh(keep[::-1], cagr[::-1], color=[NAVY, GREY, RED, GOLD, TEAL][::-1]); ax[1].set_title('(b) Compound annual return, %', loc='left')
    fig.tight_layout(); fig.savefig(FIG / 'fig9.png'); plt.close(fig)

# ---- Appendix figures --------------------------------------------------------------------------------------------
if (OUT / 'merge_check_pairs.csv').exists():
    mp = pd.read_csv(OUT / 'merge_check_pairs.csv')
    xr = (P['xle'] - rf).reindex(M) * 100; g = xr.groupby(xr.index.month)
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
    ax[0].scatter(100 * mp.bloomberg, 100 * mp.lseg, s=4, color=NAVY, alpha=.5); ax[0].plot([-60, 120], [-60, 120], color=GREY, lw=.8)
    ax[0].set_xlabel('Bloomberg monthly return, %'); ax[0].set_ylabel('LSEG daily, compounded, %'); ax[0].set_title('(a) Merge check', loc='left')
    m, se = g.mean(), g.std() / np.sqrt(g.count())
    ax[1].errorbar(m.index, m.values, yerr=1.96 * se.values, fmt='o', color=NAVY, ms=4); ax[1].axhline(0, color='black', lw=.8)
    ax[1].set_xticks(range(1, 13)); ax[1].set_title('(b) XLE excess return by calendar month, %', loc='left')
    fig.tight_layout(); fig.savefig(FIG / 'figA1.png'); plt.close(fig)

a11 = pd.read_csv(OUT / 'tableA11_size_spreads.csv')
fig, axs = plt.subplots(1, 3, figsize=(10, 2.8), sharey=True)
for a, (g, lab) in zip(axs, [('Smaller companies: High - Low', 'Smaller'), ('Larger companies: High - Low', 'Larger'),
                             ('Difference: smaller spread - larger spread (primary)', 'Difference')]):
    d = a11[a11.comparison == g]
    forest(a, list(d.score), d['mean'], d.lo, d.hi); a.set_title(lab, loc='left')
fig.tight_layout(); fig.savefig(FIG / 'figA3.png'); plt.close(fig)

if (OUT / 'figA4_size_portfolios.csv').exists():
    a4 = pd.read_csv(OUT / 'figA4_size_portfolios.csv', index_col=0); a4.index = pd.PeriodIndex(a4.index, freq='M')
    fig, ax = plt.subplots(figsize=(7, 3.4)); shade(ax)
    for k, lab, col in [('SH', 'Smaller, high-ESG half', NAVY), ('SL', 'Smaller, low-ESG half', RED), ('S', 'All smaller companies', GREY)]:
        ax.plot(ts(a4.index), growth(a4[k]), color=col, label=lab)
    logy(ax); ax.legend(frameon=False); fig.tight_layout(); fig.savefig(FIG / 'figA4.png'); plt.close(fig)

if (OUT / 'figA5_capital_discipline.csv').exists():
    a5 = pd.read_csv(OUT / 'figA5_capital_discipline.csv', index_col=0); a5.index = pd.PeriodIndex(a5.index, freq='M')
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.plot(ts(a5.index), growth(a5.strategy), color=NAVY, label='Capital-discipline strategy')
    ax.plot(ts(a5.index), growth(a5.comparator), color=GREY, label='Type-matched comparator')
    ax.legend(frameon=False); fig.tight_layout(); fig.savefig(FIG / 'figA5.png'); plt.close(fig)
print('figures written to', FIG)
