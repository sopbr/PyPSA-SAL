import numpy as np
import pandas as pd
import yaml
from basic_network import create_network
from basic_ledger import create_ledger

# Read yaml
with open("configs/base.yaml") as f:
    config = yaml.safe_load(f)

# Create network
n = create_network(config)

# Create ledger
l = create_ledger(n, config)


print("\nSocial Accounting Ledger (column pays row, synthetic EUR):")
with pd.option_context("display.width", 200, "display.max_columns", None):
    print(l.round(2).to_string(na_rep=""))

l.to_excel("actor_matrix.xlsx", sheet_name="Actor matrix")
print("\nSaved actor matrix to actor_matrix.xlsx")
