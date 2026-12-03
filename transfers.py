# ----------------------------------------------------------------------------
# Transfers from consumers
# ----------------------------------------------------------------------------
def consumer_retailer(market_price, load):
    # total that the consumer pays the retailer
    # electricity market price
    return market_price.mul(load).sum()

def consumer_state(load, vat, energy_tax, tax_reduction):
    # total that consumer pays to the state
    # VAT, energy tax (marginal and annual)
    pre_vat = load * 1000 * energy_tax - tax_reduction
    return pre_vat.mul(1 + vat).sum()

def consumer_dso(max_load, grid_fee, vat):
    # total that consumer payes DSO
    # grid fees
    return (grid_fee * (1+vat)) * (max_load * 500)

# ----------------------------------------------------------------------------
# Transfers from state
# ----------------------------------------------------------------------------
def state_wind_generator(market_price, strike_price, generation):
    # total state pays to wind generator based on when market price is below strike price
    payment = ((strike_price - market_price) * generation).clip(lower=0)
    return payment.sum()
    

# ----------------------------------------------------------------------------
# Transfers from gas generator
# ----------------------------------------------------------------------------
def gas_generator_state(co2_price, emissions_factor, efficiency, gas_gen):
    # total gas gen pays to state for co2 costs
    co2_payment = ((co2_price * emissions_factor) / efficiency) * gas_gen
    return co2_payment.sum()

# ----------------------------------------------------------------------------
# Transfers from wind generator
# ----------------------------------------------------------------------------
def wind_generator_state(market_price, strike_price, generation):
    # total wind gen pays to state for cfd clawback
    payment = ((market_price - strike_price) * generation).clip(lower=0)
    return payment.sum()


# ----------------------------------------------------------------------------
# Transfers from retailer
# ----------------------------------------------------------------------------
def retailer_wind_generator(market_price, wind_gen):
    # total retailer pays the wind generator for producing
    gen_payment = market_price * wind_gen
    return gen_payment.sum()

def retailer_gas_generator(market_price, gas_gen):
    # total retailer pays the wind generator for producing
    gen_payment = market_price * gas_gen
    return gen_payment.sum()


# ----------------------------------------------------------------------------
# Transfers from DSO
# ----------------------------------------------------------------------------

def dso_tso(load, contracted_load, contract_rate, peak_rate, fixed):
    # total transfers from DSO to TSO
    # grid tariff
    monthly_peak = load.resample("MS").max()
    contract_cost = contracted_load * 1000 * contract_rate
    peak_cost = (monthly_peak * 1000 * peak_rate).sum()
    return fixed + contract_cost + peak_cost

# ----------------------------------------------------------------------------
# Transfers from TSO
# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
# Transfers from the rest of the world
# ----------------------------------------------------------------------------