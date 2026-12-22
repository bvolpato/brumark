import pytest

from src.pricing import estimate_usage_cost, load_model_pricing_data


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_gemini_hydrogen_uses_global_standard_rates(effort):
    pricing = load_model_pricing_data()
    hydrogen = f"google/gemini-4-hydrogen:{effort}"
    usage = {
        "prompt_tokens": 1000,
        "cached_input_tokens": 200,
        "completion_tokens": 500,
        "reasoning_tokens": 400,
    }
    expected = (800 * 1.5 + 200 * 0.075 + 500 * 7.5) / 1_000_000
    assert estimate_usage_cost(hydrogen, usage, pricing) == pytest.approx(expected)


@pytest.mark.parametrize("family", ["fable", "mythos"])
@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_claude_5_2_uses_published_standard_rates(family, effort):
    pricing = load_model_pricing_data()
    usage = {
        "prompt_tokens": 1000,
        "cached_input_tokens": 200,
        "cache_write_5m_input_tokens": 100,
        "cache_write_1h_input_tokens": 150,
        "completion_tokens": 500,
    }
    cost = estimate_usage_cost(f"anthropic/{family}-5.2:{effort}", usage, pricing)
    assert cost == pytest.approx(
        (550 * 8.0 + 200 * 0.2 + 100 * 10.0 + 150 * 16.0 + 500 * 40.0) / 1_000_000
    )


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
@pytest.mark.parametrize("model_family", ["xai/grok-4.7", "xai/grok-4.6"])
def test_xai_grok_pricing_covers_standard_and_long_prompts(model_family, effort):
    pricing = load_model_pricing_data()
    model = f"{model_family}:{effort}"
    usage = {
        "prompt_tokens": 1000,
        "cached_input_tokens": 200,
        "completion_tokens": 500,
    }
    expected = (800 * 2.0 + 200 * 0.5 + 500 * 6.0) / 1_000_000
    assert estimate_usage_cost(model, usage, pricing) == pytest.approx(expected)
    long_usage = {
        "prompt_tokens": 250_000,
        "cached_input_tokens": 50_000,
        "completion_tokens": 10_000,
    }
    expected_long = (200_000 * 4.0 + 50_000 * 1.0 + 10_000 * 12.0) / 1_000_000
    assert estimate_usage_cost(model, long_usage, pricing) == pytest.approx(expected_long)


@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh", "max"])
def test_gpt_6_1_sol_assumed_pricing_matches_source_usage(effort):
    pricing = load_model_pricing_data()
    source = f"openai/gpt-5.6-sol:{'low' if effort == 'none' else effort}"
    model = f"openai/gpt-6.1-sol:{effort}"
    assert pricing[model]["assumed_pricing_from"] == source
    usage = {
        "prompt_tokens": 1000,
        "cached_input_tokens": 200,
        "cache_write_5m_input_tokens": 100,
        "cache_write_1h_input_tokens": 50,
        "completion_tokens": 800,
    }
    assert estimate_usage_cost(model, usage, pricing) == pytest.approx(
        estimate_usage_cost(source, usage, pricing)
    )


@pytest.mark.parametrize("effort", ["none", "low", "medium", "high", "xhigh", "max"])
def test_gpt_6_1_terra_uses_published_standard_rates(effort):
    pricing = load_model_pricing_data()
    model = f"openai/gpt-6.1-terra:{effort}"
    assert pricing[model]["input_cost_per_m"] == 1.0
    assert "assumed_pricing_from" not in pricing[model]
    usage = {
        "prompt_tokens": 1000,
        "cached_input_tokens": 200,
        "cache_write_30m_input_tokens": 100,
        "cache_write_12h_input_tokens": 150,
        "completion_tokens": 500,
    }
    assert estimate_usage_cost(model, usage, pricing) == pytest.approx(
        (650 * 1.25 + 150 * 2.50 + 200 * 0.05 + 500 * 5.00) / 1_000_000
    )


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
@pytest.mark.parametrize(
    ("family", "input_rate", "cached_rate", "write_30m_rate", "write_12h_rate", "output_rate"),
    [
        ("astra", 8.0, 0.4, 10.0, 20.0, 40.0),
        ("sol", 2.0, 0.1, 2.5, 5.0, 10.0),
    ],
)
def test_gpt_6_2_uses_published_standard_rates(
    effort, family, input_rate, cached_rate, write_30m_rate, write_12h_rate, output_rate
):
    pricing = load_model_pricing_data()
    model = f"openai/gpt-6.2-{family}:{effort}"
    assert "assumed_pricing_from" not in pricing[model]
    assert pricing[model]["input_cost_per_m"] == input_rate
    usage = {
        "prompt_tokens": 1000,
        "cached_input_tokens": 200,
        "cache_write_30m_input_tokens": 100,
        "cache_write_12h_input_tokens": 150,
        "completion_tokens": 500,
    }
    assert estimate_usage_cost(model, usage, pricing) == pytest.approx(
        (650 * write_30m_rate + 150 * write_12h_rate + 200 * cached_rate + 500 * output_rate)
        / 1_000_000
    )


@pytest.mark.parametrize(
    (
        "family",
        "input_rate",
        "cached_input_rate",
        "cache_write_rate",
        "output_rate",
    ),
    [
        ("sol", 4.00, 0.40, 5.00, 20.00),
        ("terra", 2.00, 0.20, 2.50, 12.00),
        ("luna", 0.20, 0.02, 0.25, 1.20),
    ],
)
def test_gpt_5_6_discounted_pricing(
    family: str,
    input_rate: float,
    cached_input_rate: float,
    cache_write_rate: float,
    output_rate: float,
) -> None:
    pricing = load_model_pricing_data()

    for effort in ("low", "medium", "high", "xhigh", "max"):
        model_pricing = pricing[f"openai/gpt-5.6-{family}:{effort}"]
        assert model_pricing["input_cost_per_m"] == input_rate
        assert model_pricing["cached_input_cost_per_m"] == cached_input_rate
        assert model_pricing["cache_write_5m_cost_per_m"] == cache_write_rate
        assert model_pricing["output_cost_per_m"] == output_rate


@pytest.mark.parametrize(
    ("family", "input_rate", "cached_input_rate", "cache_write_rate", "output_rate"),
    [
        ("sol", 2.00, 0.20, 2.50, 10.00),
        ("luna", 0.10, 0.01, 0.125, 0.50),
    ],
)
def test_gpt_6_standard_pricing_matches_openai_rates(
    family: str,
    input_rate: float,
    cached_input_rate: float,
    cache_write_rate: float,
    output_rate: float,
) -> None:
    pricing = load_model_pricing_data()

    for effort in ("none", "low", "medium", "high", "xhigh", "max"):
        model = f"openai/gpt-6-{family}:{effort}"
        model_pricing = pricing[model]
        assert model_pricing["input_cost_per_m"] == input_rate
        assert model_pricing["cached_input_cost_per_m"] == cached_input_rate
        assert model_pricing["cache_write_5m_cost_per_m"] == cache_write_rate
        assert model_pricing["output_cost_per_m"] == output_rate
        assert model_pricing["pricing_source"] == "https://developers.openai.com/api/docs/pricing"

    usage = {
        "prompt_tokens": 1000,
        "cached_input_tokens": 200,
        "completion_tokens": 500,
    }
    expected_cost = (
        (800 * cache_write_rate + 200 * cached_input_rate + 500 * output_rate)
        / 1_000_000
    )
    assert estimate_usage_cost(
        f"openai/gpt-6-{family}:low", usage, pricing
    ) == pytest.approx(expected_cost)


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_astra_pricing_covers_public_gpt_6_astra_names(effort):
    pricing = load_model_pricing_data()
    public = f"openai/gpt-6-astra:{effort}"
    assert pricing[public] == pricing["openai/gpt-6-astra"]
    rates = pricing[public]
    assert rates["input_cost_per_m"] == 10
    assert rates["cached_input_cost_per_m"] == 1
    assert rates["cache_write_5m_cost_per_m"] == 12.5
    assert rates["output_cost_per_m"] == 50
    usage = {
        "prompt_tokens": 1000,
        "cached_input_tokens": 200,
        "completion_tokens": 1000,
    }
    assert estimate_usage_cost(public, usage, pricing) == pytest.approx(0.0602)


@pytest.mark.parametrize("effort", ["low", "medium", "high", "max"])
def test_gemini_carbon_uses_published_introductory_rates(effort: str) -> None:
    pricing = load_model_pricing_data()
    model = f"google/gemini-4-carbon:{effort}"

    usage = {
        "prompt_tokens": 1000,
        "cached_input_tokens": 200,
        "completion_tokens": 800,
        "reasoning_tokens": 400,
    }
    expected = (800 * 2 + 200 * 0.10 + 800 * 10) / 1_000_000
    assert estimate_usage_cost(model, usage, pricing) == pytest.approx(expected)


def test_uncached_input_can_be_priced_as_cache_write() -> None:
    pricing = {
        "openai/gpt-5.6-sol:low": {
            "input_cost_per_m": 5.00,
            "cache_write_5m_cost_per_m": 6.25,
            "cached_input_cost_per_m": 0.50,
            "output_cost_per_m": 30.00,
            "uncached_input_writes_to_cache": True,
        }
    }
    usage = {
        "prompt_tokens": 100,
        "cached_input_tokens": 40,
        "completion_tokens": 10,
    }

    assert estimate_usage_cost(
        "openai/gpt-5.6-sol:low", usage, pricing
    ) == pytest.approx(0.000695)


def test_explicit_cache_writes_are_not_double_counted() -> None:
    pricing = {
        "test/model": {
            "input_cost_per_m": 2.00,
            "cache_write_5m_cost_per_m": 3.00,
            "cached_input_cost_per_m": 0.50,
            "output_cost_per_m": 0.00,
            "uncached_input_writes_to_cache": True,
        }
    }
    usage = {
        "prompt_tokens": 100,
        "cached_input_tokens": 10,
        "cache_write_5m_input_tokens": 30,
    }

    assert estimate_usage_cost("test/model", usage, pricing) == pytest.approx(0.000275)


@pytest.mark.parametrize(
    "prompt_tokens,input_rate,output_rate",
    [(100_000, 0.10, 0.50), (100_001, 0.50, 2.50)],
)
def test_haiku_5_5_prices_the_whole_request_by_prompt_length(
    prompt_tokens, input_rate, output_rate
):
    usage = {"prompt_tokens": prompt_tokens, "completion_tokens": 1000}
    cost = estimate_usage_cost(
        "anthropic/haiku-5.5:max", usage, load_model_pricing_data()
    )
    assert cost == pytest.approx(
        (prompt_tokens * input_rate + 1000 * output_rate) / 1_000_000
    )
