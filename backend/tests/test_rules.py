from app.rules import RuleConfig, evaluate, status_of, variacao_pct
from tests.conftest import mk


def test_official_level_kept_without_triggers():
    out = evaluate([mk(1, 10), mk(2, 10, nivel=2)], RuleConfig())
    assert out[-1]["nivel_final"] == 2 and out[-1]["regras"] == []


def test_rt_above_limit_elevates():
    out = evaluate([mk(1, 20), mk(2, 20, rt=1.25, nivel=2)], RuleConfig())
    assert out[-1]["nivel_final"] == 3 and out[-1]["regras"] == ["RT_ACIMA_LIMITE"]


def test_rt_exactly_at_limit_does_not_fire():
    assert evaluate([mk(1, 20, rt=1.2)], RuleConfig())[0]["regras"] == []


def test_rt_ignored_for_tiny_numbers():
    assert evaluate([mk(1, 1, rt=2.0)], RuleConfig())[0]["nivel_final"] == 1


def test_growth_two_consecutive_weeks():
    out = evaluate([mk(1, 100), mk(2, 135), mk(3, 180)], RuleConfig())
    assert out[1]["regras"] == [] and out[2]["regras"] == ["CRESCIMENTO_ACELERADO"]
    assert out[2]["nivel_final"] == 2


def test_growth_single_week_not_enough():
    out = evaluate([mk(1, 100), mk(2, 140), mk(3, 141)], RuleConfig())
    assert out[2]["regras"] == []


def test_growth_exactly_30pct_not_enough():
    out = evaluate([mk(1, 100), mk(2, 130), mk(3, 169)], RuleConfig())
    assert out[2]["regras"] == []


def test_cap_at_level_four_and_no_stacking():
    out = evaluate([mk(1, 100), mk(2, 140), mk(3, 200, rt=1.5, nivel=3)], RuleConfig())
    assert out[2]["regras"] == ["RT_ACIMA_LIMITE", "CRESCIMENTO_ACELERADO"] and out[2]["nivel_final"] == 4
    assert evaluate([mk(1, 50, rt=1.5, nivel=4)], RuleConfig())[0]["nivel_final"] == 4


def test_custom_thresholds_and_disable():
    rows = [mk(1, 20, rt=1.1)]
    assert evaluate(rows, RuleConfig(rt_limite=1.0))[0]["nivel_final"] == 2
    assert evaluate(rows, RuleConfig(rt_limite=1.0, ativa=False))[0]["nivel_final"] == 1


def test_status_and_variacao():
    ev = evaluate([mk(1, 100), mk(2, 150)], RuleConfig())
    assert variacao_pct(ev) == 50.0
    s = status_of(ev)
    assert s["casos_est"] == 150 and s["variacao_pct"] == 50.0
    assert status_of([]) is None
