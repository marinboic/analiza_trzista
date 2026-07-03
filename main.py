import os
import pandas as pd
from analiza import import_and_merge, download_etf_data, Analiza
from optima import Optimizacija

def runner(tickers : list, start_date : str, end_date : str):
    print("🚀 Starting Market Analysis Test Suite...")
    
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
        analysis_engine.plot_corr()
        
        print("Generating Returns Plots...")
        analysis_engine.plot_returns()
        
        print("Generating Price History Plots...")
        analysis_engine.plot_prices()
        
        print("Generating Histograms with Expected Shortfall...")
        analysis_engine.returns_hist_with_ES()
        
        print("\n✅ All reports generated successfully!")

    except Exception as e:
        print(f"\n❌ An error occurred during the test: {e}")
        print("Check if your internet connection is stable and that yfinance is installed.")

    try:
        print("\n--- Performing optimization ---")

        opt = Optimizacija(returns = returns_df, start_year = 2020, end_year = 2026, frequency = 189)

        opt.max_sharpe(0.012)

        opt.defined_return(0.1)

        opt.plot('Max Sharpe', 0.012)

        opt.plot('Defined Return', 0.012)
    except Exception as e:
        print(e)