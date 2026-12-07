"""Shared settings for the replication code.

Do ESG Ratings Give Oil and Gas Investors an Edge? Evidence from Point-in-Time Bloomberg Scores, 2019 to 2026
Suyog MC, University of California, San Diego
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'data' / 'raw'          # put the licensed Bloomberg / LSEG exports here (see README)
CLEAN = ROOT / 'data' / 'clean'      # built by 00_build_panel.py
OUT = ROOT / 'output'                # tables (.csv) and figures (.png)
for p in (CLEAN, OUT):
    p.mkdir(parents=True, exist_ok=True)

# ---- study design -------------------------------------------------------------
START, END = '2019-01', '2026-10'    # return months (94)
COST = 0.0025                        # one-way trading cost, share of value traded
MIN_FIRMS = 10                       # portfolios formed only when at least 10 firms qualify
NW_LAGS = 3                          # Newey-West lags
QUICK = os.environ.get('QUICK') == '1'   # QUICK=1 runs every test with few shuffle draws (for a fast check only)
N_SHUFFLE = 100 if QUICK else 3000     # shuffle (permutation) draws used in the paper
SEED = 20261101                      # fixed seed: shuffle tests reproduce exactly
BETA_WIN, BETA_MIN = 36, 24          # months used for company XLE betas, equation (4)
POST_LAUNCH = '2020-09'              # first month whose ranking uses a score Bloomberg published live

# Bloomberg ticker -> company name used in the paper (34 firms; Pioneer never enters a portfolio)
FIRMS = {
    'XOM US Equity': 'Exxon Mobil', 'CVX US Equity': 'Chevron', 'SHEL US Equity': 'Shell', 'BP US Equity': 'BP',
    'TTE US Equity': 'TotalEnergies', 'E US Equity': 'Eni', 'EQNR US Equity': 'Equinor', 'PBR US Equity': 'Petrobras',
    'EC US Equity': 'Ecopetrol', 'YPF US Equity': 'YPF', 'SU US Equity': 'Suncor Energy', 'CVE US Equity': 'Cenovus Energy',
    'IMO US Equity': 'Imperial Oil', 'COP US Equity': 'ConocoPhillips', 'EOG US Equity': 'EOG Resources',
    'OXY US Equity': 'Occidental', 'DVN US Equity': 'Devon Energy', 'FANG US Equity': 'Diamondback',
    'APA US Equity': 'APA Corp', 'CTRA US Equity': 'Coterra', 'OVV US Equity': 'Ovintiv', 'MUR US Equity': 'Murphy Oil',
    'CNQ US Equity': 'Canadian Natural', 'WDS US Equity': 'Woodside', 'HES US Equity': 'Hess',
    'PXD US Equity': 'Pioneer', 'MRO US Equity': 'Marathon Oil', 'EQT US Equity': 'EQT',
    'AR US Equity': 'Antero Resources', 'MPC US Equity': 'Marathon Petroleum', 'VLO US Equity': 'Valero',
    'PSX US Equity': 'Phillips 66', 'DINO US Equity': 'HF Sinclair', 'PBF US Equity': 'PBF Energy',
}
EXCLUDE = {'Pioneer'}   # Bloomberg replaced its ESG history with Exxon Mobil's after the 2024 acquisition

TYPE = {  # business type used in the paper (Table A1)
    **{f: 'Integrated' for f in ['Exxon Mobil', 'Chevron', 'Shell', 'BP', 'TotalEnergies', 'Eni', 'Equinor', 'Petrobras',
                                 'Ecopetrol', 'YPF', 'Suncor Energy', 'Cenovus Energy', 'Imperial Oil']},
    **{f: 'Producer' for f in ['ConocoPhillips', 'EOG Resources', 'Occidental', 'Devon Energy', 'Diamondback', 'APA Corp',
                               'Coterra', 'Ovintiv', 'Murphy Oil', 'Canadian Natural', 'Woodside', 'Hess', 'Pioneer',
                               'Marathon Oil', 'EQT', 'Antero Resources']},
    **{f: 'Refiner' for f in ['Marathon Petroleum', 'Valero', 'Phillips 66', 'HF Sinclair', 'PBF Energy']},
}
SCORES = ['ESG', 'E', 'S', 'G']
