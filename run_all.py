"""Run the whole replication in order. Usage:  python run_all.py        (full run, as in the paper)
                                              QUICK=1 python run_all.py  (few shuffle draws, for a fast check)"""
import subprocess, sys, time
from pathlib import Path
STEPS = ['00_build_panel.py', '01_main_portfolios.py', '02_lowg_controls.py', '03_data_versions.py', '04_lseg_scores.py',
         '05_score_changes.py', '06_risk_timing.py', '06b_fig_risk_timing.py', '07_news_event_study.py', '08_size_by_score.py',
         '09_descriptives.py', '10_wider_sample.py', '11_business_mix_valuation.py', '12_energy_funds.py',
         '13_shell_bp_events.py', '14_more_robustness.py', '15_merge_check.py', '16_figures.py', '17_descriptives_other.py']
code = Path(__file__).resolve().parent / 'code'
for s in STEPS:
    t = time.time(); print(f'\n=== {s}', flush=True)
    subprocess.run([sys.executable, s], cwd=code, check=True)
    print(f'--- {s} done in {time.time() - t:.0f}s', flush=True)
