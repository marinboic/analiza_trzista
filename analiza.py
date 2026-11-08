import pandas as pd
import numpy as np
import seaborn as sns 
import matplotlib.pyplot as plt
import os
import yfinance

def import_and_merge(path :str, start_date :str = '2008-01-01', calculate_returns : bool = True):
  df = None
  for file in os.listdir(path):
    file_name = file.split('.')
    if len(file_name) == 2:
        if file_name[1] != 'csv':
            continue
        loaded_df = pd.read_csv(os.path.join(path, file), header = 0, usecols = [1,2], names =  ['date', file_name[0]])
        loaded_df['date'] = pd.to_datetime(loaded_df['date'])
        loaded_df = loaded_df.loc[loaded_df.loc[:, 'date'] >= start_date, :]
        if df is not None:
            missing_dates = df.loc[~df.loc[:,'date'].isin(loaded_df.loc[:, 'date']), 'date']      # in case loaded df is missing dates from df
            if len(missing_dates) > 0:
                print(f'{file_name[0]} contains missing dates! Dropping...\n')
                df = df.drop(index = df.loc[df.loc[:,'date'].isin(missing_dates),:].index)          # drop the missing dates
                missing_dates = 0
            loaded_df.drop(columns = 'date', inplace = True)
            df.reset_index(inplace = True, drop = True), loaded_df.reset_index(inplace = True, drop = True)
            df = pd.concat([df, loaded_df], axis = 1)
        else:
            df = loaded_df.copy()
    else:
        continue
  df = df.dropna()
  if calculate_returns:
    returns_values = df.iloc[:, 1:].pct_change().dropna()
    returns_df = returns_values.copy()
    returns_df.insert(0, 'date', df['date'].iloc[1:])
    return df, returns_df
  else:
    return df

def download_etf_data(tickers, start_date, end_date, save_path='etf/etf_data.csv'):
    """
    Downloads ETF data from yfinance and saves it to the specified path.
    """
    
    print(f"Downloading data for {len(tickers)} tickers...")
    
    # 1. Download data
    raw_data = yfinance.download(tickers, start=start_date, end=end_date)
    
    # 2. Extract 'Close' prices
    # When downloading multiple tickers, yfinance returns a MultiIndex. 
    # We select ['Close'] which gives us a DataFrame with tickers as columns.
    df_close = raw_data['Close'].copy()
    
    # 3. Fix the Index: Move 'Date' from index to a regular column
    df_close = df_close.reset_index()
    
    # Rename the index column to 'Date' explicitly (just in case)
    df_close.rename(columns={df_close.columns[0]: 'Date'}, inplace=True)
    
    # 4. Clean data: Remove rows where all asset prices are NaN
    #df_close = df_close.dropna(how='all').reset_index(drop=True)
    
    # Create directory and save
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    df_close.to_csv(save_path, index=False)
    print(f"Success! Data saved to {save_path}")
    
    # 5. Calculate returns
    # We exclude the 'Date' column (index 0) for the percentage change
    returns_values = df_close.iloc[:, 1:].pct_change()
    #returns_values = df_close.iloc[:, 1:].pct_change().dropna()
    
    # Re-attach the date column (skipping the first row because pct_change creates a NaN)
    returns_df = returns_values.copy()
    returns_df.insert(0, 'date', df_close['Date'].iloc[1:])
    
    return returns_df

def generate_data_report(returns_df: pd.DataFrame) -> dict:
    """Generate structured data quality report. Returns dict with actionable metrics."""
    df = returns_df.copy()
    cols = df.drop(columns=['date']).columns if 'date' in df.columns else df.columns
    
    nan_counts = {c: int(df[c].isna().sum()) for c in cols}
    total_rows = len(df)
    nan_median = float(pd.Series(list(nan_counts.values())).median())  # FIX: list() conversion
    
    problematic = {c: v for c, v in nan_counts.items() if v > 2 * nan_median}
    dropna_retained = len(df.dropna()) / total_rows if total_rows > 0 else 0.0
    
    recs = []
    if problematic:
        recs.append(f"Consider dropping columns: {list(problematic.keys())}")
    if dropna_retained < 0.5:
        recs.append("Dropping NaN rows retains <50% data — consider column removal or imputation")
    elif dropna_retained < 0.9:
        recs.append("Dropping NaN rows loses >10% data — review column-specific NaN patterns")
    if not recs:
        recs.append("Data quality acceptable for analysis")
    
    report = {
        "nan_counts": nan_counts,
        "problematic_columns": problematic,
        "nan_median": nan_median,
        "total_rows": total_rows,
        "dropna_retention_ratio": dropna_retained,
        "recommendations": recs,
    }
    
    # Pretty print (keeps existing CLI behavior)
    print("\n=== Data Quality Report ===")
    print(f"Total rows: {total_rows}")
    print(f"NaN per column: {nan_counts}")
    print(f"Median NaN: {nan_median}")
    print(f"Problematic columns (>2×median): {problematic or 'None'}")
    print(f"Retention after dropna(): {dropna_retained:.1%}")
    for r in recs:
        print(f"  → {r}")
    print("===========================\n")
    
    return report

def proceed_or_trim_decision(returns_df: pd.DataFrame, report: dict = None) -> tuple[pd.DataFrame, dict]:
    """
    Interactive NaN handling. Returns (cleaned_df, decision_metadata).
    If report is None, generates it internally.
    """
    if report is None:
        report = generate_data_report(returns_df)
    
    df = returns_df.copy()
    meta = {"action": "none", "columns_dropped": [], "rows_dropped": 0, "fill_method": None}
    
    # Non-interactive fast-path: if retention >= 90%, auto-dropna and continue
    if report["dropna_retention_ratio"] >= 0.9:
        cleaned = df.dropna().reset_index(drop=True)
        meta.update(action="auto_dropna", rows_dropped=len(df) - len(cleaned))
        print(f"✅ Auto-cleaned: dropped {meta['rows_dropped']} rows ({meta['rows_dropped']/len(df):.1%})")
        return cleaned, meta
    
    # Interactive menu
    print("\n--- NaN Handling Options ---")
    print(f"  Current retention if dropna(): {report['dropna_retention_ratio']:.1%}")
    print(f"  Problematic columns: {list(report['problematic_columns'].keys()) or 'None'}")
    print("  [1] Drop rows with any NaN (dropna)")
    print("  [2] Drop problematic columns only")
    print("  [3] Forward-fill (ffill) then drop remaining NaN")
    print("  [4] Interpolate (time) then drop remaining NaN")
    print("  [5] Mean-fill per column then drop remaining NaN")
    print("  [6] Custom: drop columns exceeding __% NaN")
    print("  [7] Continue as-is (may break downstream)")
    print("  [0] Abort")
    
    while True:
        choice = input("Choose option [0-7]: ").strip()
        
        if choice == "0":
            raise KeyboardInterrupt("User aborted NaN handling")
        
        elif choice == "1":
            cleaned = df.dropna().reset_index(drop=True)
            meta.update(action="dropna", rows_dropped=len(df) - len(cleaned))
            break
        
        elif choice == "2":
            cols_to_drop = list(report["problematic_columns"].keys())
            cleaned = df.drop(columns=cols_to_drop).dropna().reset_index(drop=True)
            meta.update(action="drop_problematic_cols", columns_dropped=cols_to_drop,
                        rows_dropped=len(df) - len(cleaned))
            break
        
        elif choice == "3":
            cleaned = df.ffill().dropna().reset_index(drop=True)
            meta.update(action="ffill_then_dropna", fill_method="ffill",
                        rows_dropped=len(df) - len(cleaned))
            break
        
        elif choice == "4":
            cleaned = df.interpolate(method="time").dropna().reset_index(drop=True)
            meta.update(action="interpolate_then_dropna", fill_method="time_interpolate",
                        rows_dropped=len(df) - len(cleaned))
            break
        
        elif choice == "5":
            cleaned = df.fillna(df.mean(numeric_only=True)).dropna().reset_index(drop=True)
            meta.update(action="mean_fill_then_dropna", fill_method="mean",
                        rows_dropped=len(df) - len(cleaned))
            break
        
        elif choice == "6":
            try:
                thresh = float(input("Max NaN % per column (0-100): ").strip())
                thresh = max(0, min(100, thresh)) / 100
            except ValueError:
                print("Invalid number, using 50%")
                thresh = 0.5
            max_nan = int(thresh * len(df))
            cols_to_drop = [c for c, v in report["nan_counts"].items() if v > max_nan]
            cleaned = df.drop(columns=cols_to_drop).dropna().reset_index(drop=True)
            meta.update(action="custom_threshold_drop", columns_dropped=cols_to_drop,
                        threshold_pct=thresh*100, rows_dropped=len(df) - len(cleaned))
            break
        
        elif choice == "7":
            cleaned = df
            meta.update(action="continue_as_is")
            print("⚠️  Continuing with NaN data — downstream may fail")
            break
        
        else:
            print("Invalid choice. Enter 0-7.")
    
    print(f"✅ Done. Final shape: {cleaned.shape} (was {df.shape})")
    return cleaned, meta

class Analiza: 
    def __init__(self, returns, final_df=None):
        """
        Initialize the analysis class with the necessary data.
        :param returns: DataFrame of percentage changes (returns)
        :param final_df: DataFrame of closing prices (for price plotting)
        """
        self.returns = returns
        self.final_df = final_df

    def plot_corr(self, save_path=None):
        """Plots the correlation heatmap of the returns."""
        plt.figure(figsize=(15, 8))
        # We exclude the 'date' column for correlation
        corr_data = self.returns.drop(columns=['date']) if 'date' in self.returns.columns else self.returns
        sns.heatmap(corr_data.corr(), annot=True, fmt='.2f', linewidth=1, cmap='coolwarm')
        plt.title("Returns Correlation Heatmap")
        if save_path:
            plt.savefig(save_path, bbox_inches='tight')
        plt.show()
        plt.close()

    def plot_returns(self, save_path=None):
        """Plots a grid of returns over time."""
        # Extract names excluding the date column
        names = self.returns.columns.drop('date') if 'date' in self.returns.columns else self.returns.columns
        
        # Determine grid size
        num_plots = len(names)
        cols = 2
        rows = (num_plots // cols) + (1 if num_plots % cols != 0 else 0)
        
        fig, axs = plt.subplots(rows, cols, figsize=(18, rows * 6), sharey=True)
        axs = axs.flatten() # Flatten to iterate easily
        
        for i, name in enumerate(names):
            c = np.random.uniform(0, 1, 3)
            axs[i].plot(self.returns['date'], self.returns[name], color=c)
            axs[i].set_title(name)
            axs[i].grid(True, alpha=0.3)
            
        # Hide unused subplots
        for j in range(i + 1, len(axs)):
            fig.delaxes(axs[j])
            
        plt.tight_layout()
        if save_path:
            plt.savefig(save_path, bbox_inches='tight')
        plt.show()
        plt.close()

    def plot_prices(self, save_path=None):
        """Plots closing prices with special handling for Gold (zlato)."""
        if self.final_df is None:
            print("Error: final_df not provided during initialization.")
            return

        # Copy to avoid modifying the original data
        df_plot = self.final_df.copy()
        
        # Special Gold conversion: Adjusting for units/currency if 'zlato' is present
        if 'zlato' in df_plot.columns:
            df_plot['zlato'] = df_plot['zlato'] * 0.84 / 28.3495
            
        plt.figure(figsize=(20, 10))
        names = df_plot.columns.drop('date') if 'date' in df_plot.columns else df_plot.columns
        
        for name in names:
            c = np.random.uniform(0, 1, 3)
            alpha = np.random.uniform(0.5, 1)
            plt.plot(df_plot['date'] if 'date' in df_plot.columns else df_plot.index, 
                    df_plot[name], color=c, label=name, linewidth=2, alpha=alpha)
            
        plt.legend(loc='upper left', bbox_to_anchor=(1, 1))
        plt.grid(True)
        plt.title("Asset Price History")
        if save_path:
            plt.savefig(save_path, bbox_inches='tight')
        plt.show()
        plt.close()

    def calculate_ES(self, alpha=0.95):
        """
        Calculates the Expected Shortfall (Conditional VaR).
        Expected Shortfall is the average loss given that the loss exceeds the VaR.
        """
        # We calculate this for the whole dataframe of returns
        corr_data = self.returns.drop(columns=['date']) if 'date' in self.returns.columns else self.returns
        
        es_results = {}
        for col in corr_data.columns:
            series = corr_data[col].sort_values()
            q = int(len(series) * (1 - alpha))
            if q == 0: q = 1 # Prevent division by zero
            es_val = (-1 / q) * series[:q].sum()
            es_results[col] = es_val
        return es_results

    def returns_hist_with_ES(self, alpha=0.95, save_path=None):
        """Plots histograms of returns with ES line."""
        names = self.returns.columns.drop('date') if 'date' in self.returns.columns else self.returns.columns
        
        num_plots = len(names)
        cols = 2
        rows = (num_plots // cols) + (1 if num_plots % cols != 0 else 0)
        
        fig, axs = plt.subplots(rows, cols, figsize=(18, rows * 6))
        axs = axs.flatten()
        
        es_values = self.calculate_ES(alpha)
        
        for i, name in enumerate(names):
            c = np.random.uniform(0, 1, 3)
            axs[i].hist(self.returns[name], color=c, bins=100)
            
            es_val = es_values.get(name, 0)
            axs[i].axvline(es_val, label=f'ES ({alpha}): {np.round(es_val, 3)}', color='r', linestyle='--')
            axs[i].set_title(name)
            axs[i].legend()
            
        # Hide unused subplots
        for j in range(i + 1, len(axs)):
            fig.delaxes(axs[j])
            
        plt.tight_layout()
        if save_path:
            plt.savefig(save_path, bbox_inches='tight')
        plt.show()
        plt.close()
