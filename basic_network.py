import pypsa
import numpy as np
import pandas as pd

def market_network(config):
    """
    Create the market model that is used xto get the market clearing prices
    based on one bus (no transmission rules)
    Input: 
    - config: dictionary of network specifications
    Output:
    - n: pypsa Network object of solver single bus system
    """
    n = pypsa.Network()
    n.set_snapshots(
        pd.date_range(start=config["simulation"]["start_date"], 
                      end=config["simulation"]["end_date"],
                      freq=config["simulation"]["time_res"]))

    DOY = n.snapshots.dayofyear.values     # day of year, 1–365
    hours = n.snapshots.hour.values        # hours of day, 1-24

    # Define carriers
    add_carriers(n, config["generators"])

    # Initialize Bus
    n.add("Bus", "single_bus", v_nom = config["grid"]["v_nom"])

    # Create time varying load at load bus
    daily_shape = (
        0.55
        + 0.25 * np.exp(-((hours - 8) ** 2) / (2 * 2.0 ** 2))
        + 0.35 * np.exp(-((hours - 19) ** 2) / (2 * 2.5 ** 2))
    )
    daily_shape = pd.Series(daily_shape, index=n.snapshots)
    profile = config["demand"]["load_wind"] * daily_shape # MW

    n.add(
        "Load", 
        "load-wind", 
        bus = "single_bus",
        p_set=profile.clip(lower=0)
        )

    profile = config["demand"]["load_gas"] * daily_shape # MW
    
    n.add(
        "Load", 
        "load-gas", 
        bus = "single_bus",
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
        bus = "single_bus",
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
        bus = "single_bus",
        p_nom = config["generators"]["gas"]["capacity"],
        efficiency = config["generators"]["gas"]["efficiency"],
        marginal_cost = marginal_cost_gas
    )


    n.optimize()

    return n


def redispatch_network(config, m):
    """
    Create optimized pypsa network with two buses and model transmission limit between them to 
    simulate required redispatch
    Input:
    - config: dictionary of network specifications
    - m: market model of the network (needed for set generation)
    Output:
    - n: pypsa Network showing redispatch generator usage 
    """
    n = pypsa.Network()
    n.set_snapshots(
        pd.date_range(start=config["simulation"]["start_date"], 
                      end=config["simulation"]["end_date"],
                      freq=config["simulation"]["time_res"]))

    DOY = n.snapshots.dayofyear.values     # day of year, 1–365
    hours = n.snapshots.hour.values        # hours of day, 1-24

    # Define carriers
    add_carriers(n, config["generators"])

    # Initialize Buses
    # 2 bus network
    n.add("Bus", "wind_bus", v_nom = config["grid"]["v_nom"])
    n.add("Bus", "gas_bus", v_nom = config["grid"]["v_nom"])

    # Add line connecting buses
    n.add(
        "Link", 
        "gas-to-wind", 
        bus0 = "wind_bus", 
        bus1 = "gas_bus",
        p_nom = config["grid"]["p_nom"],
        p_min_pu=-1,
        carrier="AC"
        )

    # Create time varying load at load bus
    daily_shape = (
        0.55
        + 0.25 * np.exp(-((hours - 8) ** 2) / (2 * 2.0 ** 2))
        + 0.35 * np.exp(-((hours - 19) ** 2) / (2 * 2.5 ** 2))
    )
    daily_shape = pd.Series(daily_shape, index=n.snapshots)
    profile = config["demand"]["load_wind"] * daily_shape # MW

    n.add(
        "Load", 
        "load-wind", 
        bus = "wind_bus",
        p_set=profile.clip(lower=0)
        )

    profile = config["demand"]["load_gas"] * daily_shape # MW
    
    n.add(
        "Load", 
        "load-gas", 
        bus = "gas_bus",
        p_set=profile.clip(lower=0)
        )

    # Create time varying wind at generator bus
    t = np.arange(len(n.snapshots))        # hour index, 0 … 8759
    DOY = n.snapshots.dayofyear.values     # day of year, 1–365

    # Seasonal component: peaks around mid-January, lowest in mid-summer
    seasonal = 0.35 + 0.12 * np.cos(2 * np.pi * (DOY - 15) / 365)

    # Diurnal component: slightly windier at night, peak around 03:00
    diurnal = 0.05 * np.cos(2 * np.pi * (hours - 3) / 24)

    wind_cf = np.clip(seasonal + diurnal, 0.0, 1.0)
    wind_cf = pd.Series(wind_cf, index=n.snapshots)

    up = (m.get_switchable_as_dense("Generator", "p_max_pu") * m.generators.p_nom - m.generators_t.p).clip(0) / m.generators.p_nom
    down = -m.generators_t.p / m.generators.p_nom
    up.columns += " ramp up"
    down.columns += " ramp down"

    n.add(
        "Generator",
        "wind_generator",
        bus = "wind_bus",
        p_nom = config["generators"]["wind"]["capacity"],
        p_min_pu = m.generators_t.p["wind_generator"] / config["generators"]["wind"]["capacity"],
        p_max_pu = m.generators_t.p["wind_generator"] / config["generators"]["wind"]["capacity"],
        marginal_cost = 0
    )
    
    n.add(
        "Generator",
        "wind_down",
        bus = "wind_bus",
        p_nom = config["generators"]["wind"]["capacity"],
        p_min_pu = -m.generators_t.p["wind_generator"],
        p_max_pu = 0,
        marginal_cost = 5
    )

    # Create gas generator at generator bus
    marginal_cost_gas = (
        config["generators"]["gas"]["fuel_price"] 
        + config["generators"]["gas"]["co2_price"] 
        * config["generators"]["gas"]["emission_factor"]) / config["generators"]["gas"]["efficiency"]
    
    n.add(
        "Generator",
        "gas_generator",
        bus = "gas_bus",
        p_nom = config["generators"]["gas"]["capacity"],
        p_min_pu = m.generators_t.p["gas_generator"] / config["generators"]["gas"]["capacity"],
        p_max_pu = m.generators_t.p["gas_generator"] / config["generators"]["gas"]["capacity"],
        efficiency = config["generators"]["gas"]["efficiency"],
        marginal_cost = marginal_cost_gas
    )

    n.add(
        "Generator",
        "gas_up",
        bus = "gas_bus",
        p_nom = config["generators"]["gas"]["capacity"],
        p_min_pu = 0,
        p_max_pu = (m.get_switchable_as_dense("Generator", "p_max_pu")["gas_generator"] 
                    * m.generators.p_nom["gas_generator"] 
                    - m.generators_t.p["gas_generator"]).clip(0) / m.generators.p_nom["gas_generator"],
        efficiency = config["generators"]["gas"]["efficiency"],
        marginal_cost = marginal_cost_gas
    )

    n.add(
        "Generator",
        "gas_down",
        bus = "gas_bus",
        p_nom = config["generators"]["gas"]["capacity"],
        p_min_pu = -m.generators_t.p["gas_generator"],
        p_max_pu = 0,
        efficiency = config["generators"]["gas"]["efficiency"],
        marginal_cost = 0
        )


    n.optimize()

    return n


def add_carriers(n, generators):
    """
    Add all carriers including transmission and all generation.
    Input:
    - n: pypsa Network
    - gens: list of generators
    Output: 
    - n: updated pypsa Network
    """

    n.add("Carrier", "AC")

    missing = [name for name, g in generators.items() if "emission_factor" not in g]
    if missing:
        raise ValueError(f"No emission factor listed for: {missing}")
    else:
        n.add("Carrier", list(generators), co2_emissions=[sub["emission_factor"] for sub in generators.values()])
