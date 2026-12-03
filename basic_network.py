import pypsa
import numpy as np
import pandas as pd

def create_network(config):
    # Initialize network
    # hourly for a year
    n = pypsa.Network()
    n.set_snapshots(
        pd.date_range(config["simulation"]["start_date"], 
                      periods=config["simulation"]["timesteps"],
                      freq=config["simulation"]["time_res"]))

    DOY = n.snapshots.dayofyear.values     # day of year, 1–365
    hours = n.snapshots.hour.values        # hours of day, 1-24

    # Define carriers
    n.add("Carrier", "AC")
    n.add("Carrier", "wind", co2_emissions=config["generators"]["wind"]["emission_factor"])
    n.add("Carrier", "gas", co2_emissions=config["generators"]["gas"]["emission_factor"])  # tCO2 per MWh_thermal
    # Initialize Buses
    # 2 bus network
    n.add("Bus", "generator_bus", v_nom = config["grid"]["v_nom"])
    n.add("Bus", "load_bus", v_nom = config["grid"]["v_nom"])

    # Add line connecting buses
    n.add(
        "Line", 
        "gen_to_load", 
        bus0 = "generator_bus", 
        bus1 = "load_bus",
        r = config["grid"]["r"], 
        x = config["grid"]["x"],
        s_nom = config["grid"]["s_nom"]
        )

    # Create time varying load at load bus
    daily_shape = (
        0.55
        + 0.25 * np.exp(-((hours - 8) ** 2) / (2 * 2.0 ** 2))
        + 0.35 * np.exp(-((hours - 19) ** 2) / (2 * 2.5 ** 2))
    )
    daily_shape = pd.Series(daily_shape, index=n.snapshots)
    profile = config["demand"]["load"] * daily_shape # MW

    n.add(
        "Load", 
        "load", 
        bus = "load_bus",
        p_set=profile.clip(lower=0)
        )

    # Create time varying wind at generator bus
    t = np.arange(len(n.snapshots))        # hour index, 0 … 8759
    DOY = n.snapshots.dayofyear.values     # day of year, 1–365

    # Seasonal component: peaks around mid-January, lowest in mid-summer
    seasonal = 0.35 + 0.12 * np.cos(2 * np.pi * (DOY - 15) / 365)

    # Diurnal component: slightly windier at night, peak around 03:00
    diurnal = 0.05 * np.cos(2 * np.pi * (hours - 3) / 24)

    # Weather variability: smoothed random noise (fronts lasting a few days)
    wind_cf = np.clip(seasonal + diurnal, 0.0, 1.0)
    wind_cf = pd.Series(wind_cf, index=n.snapshots)

    n.add(
        "Generator",
        "wind_generator",
        bus = "generator_bus",
        p_nom = config["generators"]["wind"]["capacity"],
        p_max_pu = wind_cf,
        marginal_cost = 0
    )

    # Create gas generator at generator bus
    marginal_cost_gas = (
        config["generators"]["gas"]["fuel_price"] 
        + config["generators"]["gas"]["co2_price"] 
        * config["generators"]["gas"]["emission_factor"]) / config["generators"]["gas"]["efficiency"]
    n.add(
        "Generator",
        "gas_generator",
        bus = "generator_bus",
        p_nom = config["generators"]["gas"]["capacity"],
        efficiency = config["generators"]["gas"]["efficiency"],
        marginal_cost = marginal_cost_gas
    )


    n.optimize()

    return n