import pandas as pd
import pytest

@pytest.fixture
def snapshots():
    return pd.date_range("2025-01-01", periods=4, freq="h")

@pytest.fixture
def price(snapshots):
    # includes a negative hour to test edge cases
    return pd.Series([50.0, 100.0, -10.0, 0.0], index=snapshots)

@pytest.fixture
def generation(snapshots):
    return pd.Series([10.0, 20.0, 5.0, 0.0], index=snapshots)

@pytest.fixture
def load(snapshots):
    return pd.Series([150.0, 200.0, 180.0, 120.0], index=snapshots)

@pytest.fixture
def params():
    return {
        "strike": 90.0, 
        "vat": 0.21, 
        "contract_rate": 65.62, 
        "peak_rate": 7.77,
        "energy_tax": 0.92,
        "tax_reduction": 520,
        "grid_fee": 394,
        "fixed": 2760,
        "fuel_price": 35,
        "co2_price": 75,
        "contracted_load": 200,
        "emissions_factor": 0.2,
        "efficiency": 0.58,
        "household_demand": 0.002 
        }

@pytest.fixture
def bill(load,price):
    return (load * price).sum()

@pytest.fixture
def grid_bill(params):
    return params["contracted_load"]*params["grid_fee"]/params["household_demand"]