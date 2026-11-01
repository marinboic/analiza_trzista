import os
import pandas as pd
from pypfopt import EfficientFrontier
from pypfopt import risk_models
from pypfopt import expected_returns
from pypfopt import plotting
import scipy.cluster.hierarchy as sch
if not hasattr(sch, '_LINKAGE_METHODS'):
    sch._LINKAGE_METHODS = ['single', 'complete', 'average', 'weighted', 'centroid', 'median', 'ward']
from pypfopt.hierarchical_portfolio import HRPOpt
import numpy as np
import matplotlib.pyplot as plt

class Optimizacija():
  def __init__(self, returns, start_year, end_year, frequency : int = 252, results_dir : str = 'results'):

    self.frequency = frequency
    self.results_dir = results_dir
    self.df = returns.copy()
    df = self.df.loc[self.df.loc[:,'date'].dt.year.isin(list(range(start_year, end_year+1, 1))), :]
    print(df.head())
    # Exclude the 'date' column safely for covariance and expected returns calculations
    df_returns = df.loc[:, df.columns != 'date']
    # Calculate expected returns and sample covariance
    self.mu = expected_returns.mean_historical_return(df_returns, returns_data = True, frequency = self.frequency)
    self.S = risk_models.sample_cov(df_returns, returns_data = True, frequency = self.frequency)
    # Initialize storage for results
    self.results_metrics = []
    self.results_weights = pd.DataFrame()

  def _store_result(self, strategy_name, weights, ef_object=None, risk_free_rate=None, frequency=None, hrp_port=None):
      """Helper method to store weights and metrics for a given strategy."""
      # Store weights
      weights_df = pd.DataFrame(list(weights.items()), columns=['Asset', 'Weight'])
      weights_df['Strategy'] = strategy_name
      self.results_weights = pd.concat([self.results_weights, weights_df], ignore_index=True)

      # Calculate and store metrics
      if hrp_port is not None:
          exp_ret, vol, sharpe = hrp_port.portfolio_performance(verbose=False, risk_free_rate=risk_free_rate, frequency=frequency)
      elif ef_object is not None:
          exp_ret, vol, sharpe = ef_object.portfolio_performance(verbose=False, risk_free_rate=risk_free_rate)

      self.results_metrics.append({
          'Strategy': strategy_name,
          'Expected Return': exp_ret,
          'Volatility': vol,
          'Sharpe Ratio': sharpe
      })

  def max_sharpe(self, risk_free_rate):
    # Optimize for maximal Sharpe ratio
    self.ef_ms = EfficientFrontier(self.mu, self.S)
    raw_weights = self.ef_ms.max_sharpe(risk_free_rate = risk_free_rate)
    cleaned_weights = self.ef_ms.clean_weights()

    print('\nMax sharpe:')
    for name, value in cleaned_weights.items():
      if value > 0:
        print(f"{name}: {value:.4f}")

    self._store_result('Max Sharpe', cleaned_weights, ef_object=self.ef_ms, risk_free_rate=risk_free_rate)

  def defined_return(self, return_rate):
    # Optimize for defined return

    self.ef_df = EfficientFrontier(self.mu, self.S)
    raw_weights = self.ef_df.efficient_return(return_rate, market_neutral = False)
    cleaned_weights = self.ef_df.clean_weights()

    print('\nDefined return:')
    for name, value in cleaned_weights.items():
      if value > 0:
        print(f"{name}: {value:.4f}")

    self._store_result('Defined Return', cleaned_weights, ef_object=self.ef_df, risk_free_rate=0.012)

  def hierarchical_risk_parity(self):
    # Optimize per HRP algorithm

    self.hrp_port = HRPOpt(self.df.loc[:, self.df.columns != 'date'])
    weights = self.hrp_port.optimize()

    print('\nWeights given by HRP:')
    for name, value in weights.items():
      if value > 0:
        print(f"{name}: {value:.4f}")

    self._store_result('HRP', weights, hrp_port=self.hrp_port, risk_free_rate=0.012, frequency=self.frequency)

  def export_results(self, base_filename='optimization_summary'):
      """
      Exports the optimization weights and performance metrics to CSV files in the results directory.
      """
      if not hasattr(self, 'results_weights') or self.results_weights.empty:
          print("⚠️ No optimization results available to export. Run strategies first.")
          return

      os.makedirs(self.results_dir, exist_ok=True)

      weights_path = os.path.join(self.results_dir, f'{base_filename}_weights.csv')
      metrics_path = os.path.join(self.results_dir, f'{base_filename}_metrics.csv')

      # Pivot weights for better readability: Asset as rows, Strategy as columns
      weights_pivot = self.results_weights.pivot(index='Asset', columns='Strategy', values='Weight').fillna(0)
      weights_pivot.to_csv(weights_path)
      print(f"✅ Weights exported to: {weights_path}")

      # Save metrics
      if self.results_metrics:
          metrics_df = pd.DataFrame(self.results_metrics)
          metrics_df.to_csv(metrics_path, index=False)
          print(f"✅ Performance metrics exported to: {metrics_path}")


  def plot(self, type, risk_free_rate, save_path=None):
    if type in ['Max Sharpe', 'max sharpe', 'Max sharpe', 'max_sharpe']:
      print('\nMax sharpe:')
      plot_title = 'Max sharpe'
      exp_return, volatility, sharpe = self.ef_ms.portfolio_performance(verbose=True, risk_free_rate = risk_free_rate)
    else:
      print('\nDefined return:')
      plot_title = 'Defined return'
      exp_return, volatility, sharpe = self.ef_df.portfolio_performance(verbose=True, risk_free_rate = risk_free_rate)
    
    print('\nHRP:')
    exp_return_hrp, volatility_hrp, sharpe_hrp = self.hrp_port.portfolio_performance(verbose=True, risk_free_rate = risk_free_rate, frequency = self.frequency)

    f = lambda x: risk_free_rate + sharpe*x
    x = np.linspace(0,0.3,100)
    plotting.plot_efficient_frontier(EfficientFrontier(self.mu, self.S), show_tickers = True)
    plt.plot(x, f(x), label = 'Sharpe Ratio', color = 'r')
    f = lambda x: risk_free_rate + sharpe_hrp*x
    plt.plot(x, f(x), label = 'Sharpe Ratio (HRP)', color = 'g')
    plt.scatter(volatility, exp_return, marker = '*', label = f'{type}', color = 'r', s = 100)
    plt.scatter(volatility_hrp, exp_return_hrp, marker = '+', label = 'HRP', color = 'g', s = 100)
    plt.title(plot_title)
    plt.legend()
    if save_path:
      plt.savefig(save_path, bbox_inches='tight')
    plt.show()
    plt.close()
