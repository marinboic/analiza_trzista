import os
import pandas as pd
import matplotlib.pyplot as plt
from analiza import import_and_merge, download_etf_data, Analiza, generate_data_report, proceed_or_trim_decision
from optima import Optimizacija

# Results directory
RESULTS_DIR = 'results'

def runner(tickers : list = None, start_date : str = None, end_date : str = None):
    # Create results directory if it doesn't exist
    os.makedirs(RESULTS_DIR, exist_ok=True)
    
    print("🚀 Starting Market Analysis Test Suite...")
    if tickers is None:
        tickers = []
        user_input = None
        print('You will repeatelly be asked to input tickers. When you wish to stop, write "stop".\n')
        while user_input != 'stop':
            user_input = input('\nTicker: ')
            if user_input != 'stop':
                tickers.append(user_input)
    # Date validation helper
    def validate_date(date_str: str) -> bool:
        import re
        pattern = r'^\d{4}-\d{2}-\d{2}$'
        if not re.match(pattern, date_str):
            return False
        try:
            pd.to_datetime(date_str)
            return True
        except:
            return False

    def is_directory_populated(path: str) -> bool:
        """Recursively check if a directory contains any CSV files."""
        for root, dirs, files in os.walk(path):
            for file in files:
                if file.lower().endswith('.csv'):
                    return True
        return False

    if start_date is None:
        while True:
            start_date = input('\nStart date(yyyy-mm-dd): ')
            if validate_date(start_date):
                break
            print("❌ Invalid date format. Please use yyyy-mm-dd (e.g., 2020-01-01)")
    if end_date is None:
        while True:
            end_date = input('\nEnd date(yyyy-mm-dd): ')
            if validate_date(end_date):
                break
            print("❌ Invalid date format. Please use yyyy-mm-dd (e.g., 2020-01-01)")

    # --- STEP 1: Data Acquisition ---
    print("\n--- Step 1: Downloading ETF Data ---")
    # This will download and save the data to etf/etf_data.csv
    
    returns_df = download_etf_data(tickers = tickers , start_date = start_date, end_date = end_date, save_path='etf/etf_data.csv')
    
    price_df = pd.read_csv('etf/etf_data.csv')
    price_df.rename(columns = {'Date' : 'date'}, inplace = True)
    price_df['date'] = pd.to_datetime(price_df['date'])

    print("✅ Data successfully downloaded and saved.")

    # Import additional data from available directories
    additional_dirs = ['./other', './gold']
    for data_dir in additional_dirs:
        if is_directory_populated(data_dir):
            print(f"📦 Importing additional data from {data_dir}...")
            prices, returns_df_2 = import_and_merge(data_dir, start_date = start_date, calculate_returns = True)

            returns_df = pd.merge(returns_df, returns_df_2, on = 'date')
            price_df = pd.merge(price_df, prices, on = 'date')
            print(f"✅ Successfully merged data from {data_dir}.")
        else:
            print(f"ℹ️  Skipping {data_dir}: No CSV files found.")

    # --- PRE-ANALYSIS STEP ---
    report = generate_data_report(returns_df)
    returns_df, clean_meta = proceed_or_trim_decision(returns_df, report)

    # --- STEP 2: Analysis Initialization ---
    print("\n--- Step 2: Initializing Analysis Engine ---")
    analysis_engine = Analiza(returns=returns_df, final_df=price_df)
    print("✅ Analysis engine ready.")

    # --- STEP 3: Running Visualizations ---
    print("\n--- Step 3: Generating Reports ---")
    
    print("Generating Correlation Heatmap...")
    analysis_engine.plot_corr(save_path=os.path.join(RESULTS_DIR, 'correlation_heatmap.png'))
    
    print("Generating Returns Plots...")
    analysis_engine.plot_returns(save_path=os.path.join(RESULTS_DIR, 'returns_plots.png'))
    
    print("Generating Price History Plots...")
    analysis_engine.plot_prices(save_path=os.path.join(RESULTS_DIR, 'price_history.png'))
    
    print("Generating Histograms with Expected Shortfall...")
    analysis_engine.returns_hist_with_ES(save_path=os.path.join(RESULTS_DIR, 'returns_histograms.png'))
    
    print("\n✅ All reports generated successfully!")
    
    print(f"\n📁 Results saved to: {RESULTS_DIR}/")

    # --- STEP 4: Optimization ---
    print("\n--- Performing optimization ---")
    # Reflect the real date range of the merged/cleaned returns_df
    # (the inner-join and dropna() may have trimmed the head/tail of the user-supplied range).
    returns_df['date'] = pd.to_datetime(returns_df['date'])
    real_start = returns_df['date'].min()
    real_end = returns_df['date'].max()
    print(f"Effective optimization window: {real_start.date()} -> {real_end.date()}")
    if real_start.month <= 6:  # start date is between the first and sixth month
        frequency = 252
    else:
        frequency = 126
    opt = Optimizacija(returns = returns_df, start_year = real_start.year, end_year = real_end.year, frequency = frequency)

    try:

        opt.max_sharpe(0.012)

    except Exception as e:
        print(f"\n❌ An error occurred during the test: {e}")

    try:

        opt.defined_return(0.1)
    
    except Exception as e:
        print(f"\n❌ An error occurred during the test: {e}")

    try:

        opt.hierarchical_risk_parity()
    
    except Exception as e:
        print(f"\n❌ An error occurred during the test: {e}")

    try:

        opt.plot('Max Sharpe', 0.012, save_path=os.path.join(RESULTS_DIR, 'max_sharpe_efficient_frontier.png'))

        opt.plot('Defined Return', 0.012, save_path=os.path.join(RESULTS_DIR, 'defined_return_efficient_frontier.png'))

        # --- STEP 5: Export Optimization Results ---
        print("\n--- Exporting optimization results ---")
        opt.export_results()

    except Exception as e:
        print(f"\n❌ An error occurred during the test: {e}")

if __name__ == "__main__":
    runner()