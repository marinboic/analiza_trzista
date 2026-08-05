# Analiza Tržišta (Market Analysis)

A Python toolkit for **financial market analysis and portfolio optimization**. The project downloads historical ETF data, merges it with locally supplied asset data (e.g. stocks, gold), runs a set of statistical analyses, and produces efficient-frontier portfolio optimizations. All charts and reports are written to the `results/` folder.

The codebase is organized as a small pipeline:

| File           | Purpose                                                                                                                                   |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `main.py`      | Entry point. Collects tickers / date range from the user (or from arguments), drives the full pipeline.                                 |
| `analiza.py`   | Data acquisition (yfinance + local CSVs) and the `Analiza` class — correlation heatmaps, returns/price plots, returns histograms with Expected Shortfall. |
| `optima.py`    | `Optimizacija` class — wraps [PyPortfolioOpt](https://github.com/robertmartin8/PyPortfolioOpt) to compute max-Sharpe and defined-return portfolios and to plot the efficient frontier. |
| `run.bat`      | Convenience launcher for Windows: creates `.venv` if needed, installs requirements, runs `main.py`.                                       |

```
.
├── analiza.py        # Data + Analiza class
├── optima.py         # Optimizacija class
├── main.py           # Pipeline runner / CLI entry point
├── requirements.txt  # Python dependencies
├── run.bat           # Windows convenience launcher
├── etf/              # yfinance ETF data (CSV cache)
├── gold/             # (Reserved) local gold data
├── other/            # Other local assets, e.g. dionicki.csv (stocks)
└── results/          # Generated charts and reports
```

## Features

- **Automatic data acquisition** — pulls daily close prices for any list of tickers via `yfinance`.
- **Local data merging** — merges ETF data with any CSVs placed in `other/` (or `gold/`) using a two-column `date, value` format.
- **Statistical analysis**
  - Pearson correlation heatmap of returns.
  - Time-series plots of returns per asset.
  - Historical price-history plot (with automatic unit conversion for `zlato` — gold).
  - Returns histograms annotated with **Expected Shortfall (CVaR)** at a configurable confidence level (default 95%).
- **Portfolio optimization (Markowitz)**
  - **Max-Sharpe** portfolio.
  - **Defined-return** portfolio for a user-supplied target return.
  - Efficient frontier plots with the Capital Allocation Line (CAL) and the chosen portfolio marked.
- All outputs are saved as PNG files under `results/`.

## Requirements

- Python **3.9+** (the project uses `pandas`, `yfinance`, `PyPortfolioOpt`; 3.9 is the safe minimum for these libraries).
- Windows is supported out of the box via `run.bat`. On Linux / macOS you can run the equivalent commands manually (see below).
- An internet connection is required the first time you fetch data through `yfinance`.

Python packages (also listed in `requirements.txt`):

- [`yfinance`](https://pypi.org/project/yfinance/)
- `pandas`
- `matplotlib`
- `seaborn`
- `numpy`
- [`PyPortfolioOpt`](https://pypi.org/project/PyPortfolioOpt/)

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/marinboic/analiza_trzista.git
cd analiza_trzista
```

### 2. Create a virtual environment and install dependencies

#### Windows (using the bundled `run.bat`)

The provided `run.bat` will create a `.venv` automatically on first run, install all requirements, and launch the program:

```bat
run.bat
```

#### Windows (manual)

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

#### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Usage

### Interactive run

`main.py` ships with a fully interactive CLI:

```bash
python main.py
```

You will be prompted for:

1. **Tickers** — enter Yahoo Finance symbols one at a time (e.g. `SPY`, `AGG`, `SMGB.L`). Type `stop` when you're done.
2. **Start date** — format `YYYY-MM-DD`, e.g. `2020-01-01`.
3. **End date** — format `YYYY-MM-DD`, e.g. `2024-12-31`.

The script then:

1. Downloads the requested ETF data to `etf/etf_data.csv`.
2. Loads every CSV in `other/` (each expected to have a `date` column in column index 1 and the value column in index 2) and merges them with the ETF data on `date`.
3. Generates the analysis charts in `results/`.
4. Runs the optimization and produces the efficient frontier plots.

### Programmatic / parameterized run

`main.py` exposes a `runner()` function with the signature:

```python
def runner(tickers: list = None, start_date: str = None, end_date: str = None):
    ...
```

You can call it from your own scripts / notebooks and skip the interactive prompts:

```python
from main import runner

runner(
    tickers=["SPY", "AGG", "SMGB.L"],
    start_date="2020-01-01",
    end_date="2024-12-31",
)
```

### Expected outputs

After a successful run you'll find the following PNG files inside `results/`:

| File                                  | Description                                                                 |
| ------------------------------------- | --------------------------------------------------------------------------- |
| `correlation_heatmap.png`             | Pearson correlation matrix of daily returns.                                |
| `returns_plots.png`                   | Time series of returns per asset.                                           |
| `price_history.png`                   | Closing prices over time (with automatic unit handling for `zlato`).        |
| `returns_histograms.png`              | Histograms of returns with the Expected Shortfall (CVaR) line at 95%.       |
| `max_sharpe_efficient_frontier.png`   | Efficient frontier with the **Max-Sharpe** portfolio highlighted.           |
| `defined_return_efficient_frontier.png` | Efficient frontier with the **Defined-Return** (target = 10%) portfolio.  |

## Data formats

### ETF data (downloaded automatically)

Generated by `yfinance` and stored at `etf/etf_data.csv`:

```
Date,SMGB.L
2020-12-10,15.32800006866455
2020-12-11,15.057000160217285
...
```

You usually don't need to touch this file — it is overwritten on every run. If you want to keep a stable cache, copy the file somewhere else first or commit a renamed copy (the `etf/` folder is otherwise git-ignored except for `.gitkeep`).

### Local CSVs (placed in `other/` or `gold/`)

The merge logic in `analiza.py:import_and_merge` reads every `*.csv` file in the given folder and assumes the following structure:

- The CSV **must have at least two columns**.
- Column index 1 = `date` (parseable as a date, e.g. `YYYY-MM-DD` or anything `pd.to_datetime` understands).
- Column index 2 = the asset's price/return value.
- The filename (without extension) becomes the column name in the merged dataset (e.g. `dionicki.csv` → column `dionicki`).
- Any dates that are not present in **all** files are dropped — this keeps the merged time series aligned for returns/optimization.

Example `other/dionicki.csv` (the stocks file shipped with the repo):

```
x,0,1,2,3
1128384000000,2005-10-04,13.2723,0.00,20051004
1128470400000,2005-10-05,13.2688,-0.03,20051005
...
```

The `gold/` folder is reserved for gold data following the same convention; the column name `zlato` triggers an automatic unit conversion in `plot_prices()` (grams → troy ounces).

## Customization

A few parameters you may want to tweak in `main.py` / `optima.py`:

- **Risk-free rate** used for the Max-Sharpe portfolio: default `0.012` (1.2%) — see `opt.max_sharpe(0.012)` and `opt.plot(..., 0.012, ...)` in `main.py`.
- **Target return** for the defined-return portfolio: default `0.1` (10%) — see `opt.defined_return(0.1)` in `main.py`.
- **Annualization frequency** (`frequency`): `252` trading days when the optimization window starts in the first half of the year, `126` otherwise — see `main.py` (heuristic that you can adjust to your data).
- **Expected Shortfall confidence level**: `alpha=0.95` (default in `Analiza.returns_hist_with_ES`).

## Contributing

Contributions are very welcome — bug reports, feature requests, documentation fixes, and pull requests. To get started:

1. **Fork** the repository and clone your fork.
2. **Create a branch** for your change:
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Set up a virtual environment** and install the requirements:
   ```bash
   python -m venv .venv
   source .venv/bin/activate   # or .venv\Scripts\activate on Windows
   pip install -r requirements.txt
   ```
4. **Make your changes.** A few guidelines:
   - Keep the public function signatures (`runner`, `Analiza`, `Optimizacija`) backward compatible when possible.
   - Add or update docstrings for any new public function.
   - If you change I/O formats (e.g. the local CSV layout), please document it in the *Data formats* section of this README and bump the file naming if needed.
   - Make sure `python main.py` still runs end-to-end with at least one ticker.
5. **Commit** with a clear message and **push** to your fork.
6. **Open a Pull Request** against `main` on [marinboic/analiza_trzista](https://github.com/marinboic/analiza_trzista) describing what you changed and why. Screenshots of new plots are very helpful.

### Ideas for contributions

- Add support for **log-returns** in addition to simple returns.
- Add **rolling-window** statistics (rolling volatility, rolling Sharpe, drawdowns).
- Add more portfolio objectives (minimum volatility, risk parity, Ledoit-Wolf shrinkage).
- Add **export to CSV/Excel** of the optimal weights.
- Add **unit tests** (e.g. for `import_and_merge`, `calculate_ES`) and a CI workflow.
- Improve internationalization / language support — the code is currently bilingual (comments in Croatian, identifiers in English) and contributions that help finish the migration are welcome.

## License

No license file is currently included in this repository. Until one is added, please treat the code as **all rights reserved** by the author and contact the maintainer before redistributing.

## Acknowledgements

- [yfinance](https://github.com/ranaroussi/yfinance) — market data download.
- [PyPortfolioOpt](https://github.com/robertmartin8/PyPortfolioOpt) — efficient-frontier math and plotting.
- [pandas](https://pandas.pydata.org/), [NumPy](https://numpy.org/), [Matplotlib](https://matplotlib.org/), [Seaborn](https://seaborn.pydata.org/) — the data and visualization stack that makes this small project possible.