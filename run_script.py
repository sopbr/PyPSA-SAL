import numpy as np
import pandas as pd
import yaml
from basic_network import market_network, redispatch_network
from basic_ledger import create_ledger

# Read yaml
with open("configs/base.yaml") as f:
    config = yaml.safe_load(f)

# Create network
m = market_network(config)

market_price = m.buses_t.marginal_price["single_bus"]

n = redispatch_network(config, m)

# Create ledger
l = create_ledger(n, market_price, config)


print("\nSocial Accounting Ledger (column pays row, synthetic EUR):")
with pd.option_context("display.width", 200, "display.max_columns", None):
    print(l.round(2).to_string(na_rep=""))

l.to_excel("actor_matrix.xlsx", sheet_name="Actor matrix")
print("\nSaved actor matrix to actor_matrix.xlsx")
