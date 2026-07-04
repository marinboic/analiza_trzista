from pypfopt import EfficientFrontier
from pypfopt import risk_models
from pypfopt import expected_returns
from pypfopt import plotting
import numpy as np
import matplotlib.pyplot as plt

class Optimizacija():
  def __init__(self, returns, start_year, end_year, frequency : int = 252):

    df = returns.copy()
    df = df.loc[df.loc[:,'date'].dt.year.isin(list(range(start_year, end_year+1, 1))), :]
    print(df.head())
    # Calculate expected returns and sample covariance
    self.mu = expected_returns.mean_historical_return(df.iloc[:,1:], returns_data = True, frequency = frequency)
    self.S = risk_models.sample_cov(df.iloc[:,1:], returns_data = True, frequency = frequency)

  def max_sharpe(self, risk_free_rate):
    # Optimize for maximal Sharpe ratio
    self.ef_ms = EfficientFrontier(self.mu, self.S)
    raw_weights = self.ef_ms.max_sharpe(risk_free_rate = risk_free_rate)
    cleaned_weights = self.ef_ms.clean_weights()

    print('Max sharpe:')
    for name, value in cleaned_weights.items():
      if value > 0:
        print(f"{name}: {value:.4f}")
  
  def defined_return(self, return_rate):
    # Optimize for defined return

    self.ef_df = EfficientFrontier(self.mu, self.S)
    raw_weights = self.ef_df.efficient_return(return_rate, market_neutral = False)
    cleaned_weights = self.ef_df.clean_weights()

    print('Defined return:')
    for name, value in cleaned_weights.items():
      if value > 0:
        print(f"{name}: {value:.4f}")


  def plot(self, type, risk_free_rate, save_path=None):
    if type in ['Max Sharpe', 'max sharpe', 'Max sharpe', 'max_sharpe']:
      print('Max sharpe:')
      plot_title = 'Max sharpe'
      exp_return, volatility, sharpe = self.ef_ms.portfolio_performance(verbose=True, risk_free_rate = risk_free_rate)
    else:
      print('Defined return')
      plot_title = 'Defined return'
      exp_return, volatility, sharpe = self.ef_df.portfolio_performance(verbose=True, risk_free_rate = risk_free_rate)
    
    f = lambda x: risk_free_rate + sharpe*x
    x = np.linspace(0,0.3,100)
    plotting.plot_efficient_frontier(EfficientFrontier(self.mu, self.S), show_tickers = True)
    plt.plot(x, f(x))
    plt.scatter(volatility, exp_return, marker = '*', label = f'{type}', color = 'r', s = 100)
    plt.title(plot_title)
    plt.legend()
    if save_path:
      plt.savefig(save_path, bbox_inches='tight')
    plt.show()
    plt.close()
