import pandas as pd
from transfers import *
import pytest

def test_consumer_retailer(price, load):
    # (50*150) + (100*200) + (-10*180) + (0*120)
    transfer = consumer_retailer(price, load)
    assert transfer == 25700

def test_consumer_state(load, params, bill, grid_bill):
    #  (((150 * 1000 * 0.92 - 520) + (200 * 1000 * 0.92 - 520) + (180 * 1000 * 0.92 - 520) + (120 * 1000 * 0.92 - 520)) * 1.21)
    # + ((50*150) + (100*200) + (-10*180) + (0*120)) * 0.21
    # + (394 * 200 * 500) * 0.21

    transfer = consumer_state(
        load, 
        params["vat"], 
        params["energy_tax"], 
        params["tax_reduction"],
        bill,
        grid_bill)
    assert transfer == 9000460.2

def test_consumer_dso(params):
    # 394 * 200 * 500
    transfer = consumer_dso(
        params["contracted_load"], 
        params["grid_fee"],
        params["household_demand"])
    assert transfer == 39400000

def test_state_wind_generator(price, generation, params):
    #  (90 - 50) * 10
    # + (90 - (-10)) * 5
    # + (90 - 0) * 0

    transfer = state_wind_generator(price, params["strike"], generation)
    assert transfer == 900

def test_gas_generator_state(params, generation):
    # (75 * 0.2) / 0.58 * (10 + 20 + 5)
    transfer = gas_generator_state(
        params["co2_price"], 
        params["emissions_factor"],
        params["efficiency"],
        generation)
    assert transfer == pytest.approx(905.1724)

def test_wind_generator_state(price, params, generation):
    # (100 - 90) * 20
    transfer = wind_generator_state(
        price,
        params["strike"],
        generation
    )
    assert transfer == 200

def test_retailer_wind_generator(price, generation):
    # (50 * 10) + (100 * 20) + (-10 * 5) + (0 * 0)
    transfer = retailer_wind_generator(price, generation)
    assert transfer == 2450

def test_retailer_gas_generator(price, generation):
    # (50 * 10) + (100 * 20) + (-10 * 5) + (0 * 0)
    transfer = retailer_gas_generator(price, generation)
    assert transfer == 2450

def test_dso_tso(load, params):
    # (200 * 1000 * 7.77) + 200 * 1000 * 65.62 + 2760
    transfer = dso_tso(
        load,
        params["contracted_load"],
        params["contract_rate"],
        params["peak_rate"],
        params["fixed"])
    assert transfer == 14680760