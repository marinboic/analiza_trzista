import os
import pandas as pd
import matplotlib.pyplot as plt
from analiza import import_and_merge, download_etf_data, Analiza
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

    try:
        # --- STEP 1: Data Acquisition ---
        print("\n--- Step 1: Downloading ETF Data ---")
        # This will download and save the data to etf/etf_data.csv
        
        returns_df = download_etf_data(tickers = tickers , start_date = start_date, end_date = end_date, save_path='etf/etf_data.csv')
        
        # To test plot_prices, we need the original price data (not just returns)
        # Let's load the CSV we just saved
        price_df = pd.read_csv('etf/etf_data.csv')
        
        print("✅ Data successfully downloaded and saved.")

        prices_hpb, returns_df_hpb = import_and_merge('./other', start_date = start_date, calculate_returns = True)

        returns_df = pd.merge(returns_df, returns_df_hpb, on = 'date')

        # --- STEP 2: Analysis Initialization ---
        print("\n--- Step 2: Initializing Analysis Engine ---")
        # We pass both the returns (for correlations/ES) and price_df (for price plots)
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
        opt = Optimizacija(returns = returns_df, start_year = 2020, end_year = 2026, frequency = 189)

        opt.max_sharpe(0.012)

        opt.defined_return(0.1)

        opt.plot('Max Sharpe', 0.012, save_path=os.path.join(RESULTS_DIR, 'max_sharpe_efficient_frontier.png'))

        opt.plot('Defined Return', 0.012, save_path=os.path.join(RESULTS_DIR, 'defined_return_efficient_frontier.png'))

    except NameError as e:
        print(f"\n❌ A variable is undefined: {e}")
        print("The previous step may have failed. Check the error above.")
    except Exception as e:
        print(f"\n❌ An error occurred during the test: {e}")
        print("Check if your internet connection is stable and that yfinance is installed.")

if __name__ == "__main__":
    runner()