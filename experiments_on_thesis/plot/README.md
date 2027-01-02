# Figures of the thesis

These scripts draw the nine result figures in Section 5.2 of the thesis. They need
[Matplotlib](https://matplotlib.org) (tested with version 3.8):

```bash
python3 -m pip install matplotlib
```

Run them from the main folder of the repository:

```bash
python3 experiments_on_thesis/plot/plot_parameters.py
python3 experiments_on_thesis/plot/plot_comparison.py
```

The PDF files are written to `experiments_on_thesis/plot/output`.

| Figure | Script | File | Data |
| --- | --- | --- | --- |
| 5.3 | `plot_parameters.py` | `alpha_gap.pdf` | `group1_alpha.json` |
| 5.4 | `plot_parameters.py` | `aging_change.pdf` | `group2_aging.json` |
| 5.5 | `plot_parameters.py` | `aging_tradeoff.pdf` | `group2_aging.json` |
| 5.6 | `plot_comparison.py` | `load_improvement.pdf` | `group3_to_7.csv` |
| 5.7 | `plot_comparison.py` | `variability_bars.pdf` | `group3_to_7.csv` |
| 5.8 | `plot_comparison.py` | `overload_timeline.pdf` | `group5_intervals.csv` |
| 5.9 | `plot_comparison.py` | `release_times_bars.pdf` | `group3_to_7.csv` |
| 5.10 | `plot_comparison.py` | `task_mix_improvement.pdf` | `group3_to_7.csv` |
| 5.11 | `plot_comparison.py` | `switch_cost_arrows.pdf` | `group3_to_7.csv` |

`data/` has the results of the experiments, so the simulations do not have to be run again.
The steps in [`experiments_on_thesis/README.md`](../README.md) produce the same values. The
colors and fonts are in `theme.py`. The figures in the thesis use Liberation Sans. If it is not
installed, Arial is used, which looks almost the same.

Figure 5.2 is not drawn here. It was exported from `tools/timeline_compare.html`.
