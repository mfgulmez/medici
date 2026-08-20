from src.signals.rules import StrategyRules


def test_strategy_rules_get_tunable_params():
    rules = StrategyRules(
        rsi_oversold=22,
        rsi_overbought=78,
        dip_buy_atr_multiplier=2.5,
        profit_take_atr_multiplier=3.5,
    )

    params = rules.get_tunable_params()

    assert isinstance(params, dict)
    assert params["rsi_oversold"] == 22
    assert params["rsi_overbought"] == 78
    assert params["dip_buy_atr_multiplier"] == 2.5
    assert params["profit_take_atr_multiplier"] == 3.5
    assert "sma_short" in params
    assert "atr_period" in params


def test_strategy_rules_defaults():
    rules = StrategyRules()
    params = rules.get_tunable_params()

    assert params["dip_buy_atr_multiplier"] == 2.0
    assert params["profit_take_atr_multiplier"] == 3.0
    assert params["rsi_oversold"] == 30
    assert params["rsi_overbought"] == 70
