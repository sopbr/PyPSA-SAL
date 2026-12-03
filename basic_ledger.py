import pandas as pd
import yaml
import numpy as np
from basic_network import create_network
from transfers import *

# 11. Actor x actor matrix (one user-defined equation per cell)
# ---------------------------------------------------------------------------
# Convention: ROW = payer, COLUMN = receiver, value in synthetic EUR over the
# horizon. (Flip it if your table means the opposite - only the equations
# below care.)
#
# HOW TO SET A CELL: find its line in EQUATIONS and replace `None` with
#   - a number:              (ST, WG): 120.0,
#   - or a function of `n`:  (ST, WG): lambda n: n.generators_t.p["dr_8"].sum() * 5,
# Cells left as `None` stay blank in the output.

# read_yaml
with open("configs/base.yaml") as f:
    config = yaml.safe_load(f)

# create network
n = create_network(config)

# pull common parameters
market_price = n.buses_t.marginal_price["generator_bus"].mul(n.snapshot_weightings.objective, axis=0)
load = n.loads_t.p_set.mul(n.snapshot_weightings.objective, axis=0)["load"]
wind_gen = n.generators_t.p["wind_generator"]
gas_gen = n.generators_t.p["gas_generator"]


ACTORS = [
    "Consumer",
    "State",
    "Gas Generator",
    "Wind Generator",
    "Retailer",
    "DSO",
    "TSO",
    "Rest of World",
]
C, ST, GG, WG, RT, DSO, TSO, ROW = ACTORS  # short aliases for the dict keys

# --- One entry per cell: (payer, receiver): None | number | lambda n: ... ---
EQUATIONS = {
    # Row: Consumer
    (C, C): None,
    (C, ST): consumer_state(
                    load, 
                    config["taxes"]["vat"], 
                    config["taxes"]["energy_tax"], 
                    config["taxes"]["tax_reduction"]
                ),
    (C, GG): None,
    (C, WG): None,
    (C, RT): consumer_retailer(
                    market_price, 
                    load,
                ),
    (C, DSO): consumer_dso(
                    config["demand"]["load"],
                    config["taxes"]["grid_fee"],
                    config["taxes"]["vat"]   
                ),
    (C, TSO): None,
    (C, ROW): None,

    # Row: State
    (ST, C): None,
    (ST, ST): None,
    (ST, GG): None,
    (ST, WG): state_wind_generator(
                    market_price,
                    config["generators"]["wind"]["strike_price"],
                    wind_gen
                ),
    (ST, RT): None,
    (ST, DSO): None,
    (ST, TSO): None,
    (ST, ROW): None,

    # Row: Gas Generator
    (GG, C): None,
    (GG, ST): gas_generator_state(
                    config["generators"]["gas"]["co2_price"],
                    config["generators"]["gas"]["emission_factor"],
                    config["generators"]["gas"]["efficiency"],
                    gas_gen
                ),
    (GG, GG): None,
    (GG, WG): None,
    (GG, RT): None,
    (GG, DSO): None,
    (GG, TSO): None,
    (GG, ROW): None,

    # Row: Wind Generator
    (WG, C): None,
    (WG, ST): wind_generator_state(
                    market_price,
                    config["generators"]["wind"]["strike_price"],
                    wind_gen
                ),
    (WG, GG): None,
    (WG, WG): None,
    (WG, RT): None,
    (WG, DSO): None,
    (WG, TSO): None,
    (WG, ROW): None,

    # Row: Retailer
    # Example: demand-response compensation paid to flexible consumers.
    (RT, C): None,
    (RT, ST): None,
    (RT, GG): retailer_gas_generator(
                    market_price,
                    gas_gen
                ),
    (RT, WG): retailer_wind_generator(
                    market_price,
                    wind_gen
                ),
    (RT, RT): None,
    (RT, DSO): None,
    (RT, TSO): None,
    (RT, ROW): None,

    # Row: DSO
    (DSO, C): None,
    (DSO, ST): None,
    (DSO, GG): None,
    (DSO, WG): None,
    (DSO, RT): None,
    (DSO, DSO): None,
    (DSO, TSO): dso_tso(
                    load,
                    config["demand"]["load"],
                    config["grid_tariff"]["contract_rate"],
                    config["grid_tariff"]["peak_rate"],
                    config["grid_tariff"]["fixed"]
    ),
    (DSO, ROW): None,

    # Row: TSO
    (TSO, C): None,
    (TSO, ST): None,
    (TSO, GG): None,
    (TSO, WG): None,
    (TSO, RT): None,
    (TSO, DSO): None,
    (TSO, TSO): None,
    (TSO, ROW): None,

    # Row: Rest of World
    (ROW, C): None,
    (ROW, ST): None,
    (ROW, GG): None,
    (ROW, WG): None,
    (ROW, RT): None,
    (ROW, DSO): None,
    (ROW, TSO): None,
    (ROW, ROW): None,
}


def build_actor_matrix(network, equations, actors=ACTORS):
    """Evaluate each cell's equation and return an actors x actors DataFrame."""
    valid = {(r, c) for r in actors for c in actors}
    bad = set(equations) - valid
    if bad:
        raise KeyError(f"Unknown actor pair(s) in EQUATIONS: {sorted(bad)}")

    matrix = pd.DataFrame(np.nan, index=actors, columns=actors, dtype=float)
    for (col, row), eq in equations.items():
        if eq is None:
            continue
        try:
            matrix.loc[row, col] = float(eq(network) if callable(eq) else eq)
        except Exception as exc:
            raise RuntimeError(f"Equation for cell ({col} -> {row}) failed: {exc}") from exc
    return matrix


actor_matrix = build_actor_matrix(n, EQUATIONS)

print("\nActor matrix (row pays column, synthetic EUR):")
with pd.option_context("display.width", 200, "display.max_columns", None):
    print(actor_matrix.round(2).to_string(na_rep=""))

actor_matrix.to_csv("actor_matrix.csv")
try:
    actor_matrix.to_excel("actor_matrix.xlsx", sheet_name="Actor matrix")
    print("\nSaved actor matrix to actor_matrix.csv and actor_matrix.xlsx")
except ImportError:  # openpyxl not installed
    print("\nSaved actor matrix to actor_matrix.csv (install openpyxl for .xlsx)")