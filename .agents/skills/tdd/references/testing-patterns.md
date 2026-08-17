# Testing Patterns in Medici

This document outlines standard testing patterns for the Medici project using Python and `pytest`.

## Good vs. Bad Tests

### Bad Test
Testing implementation details instead of behavior:
```python
def test_calculate_moving_average():
    # Bad: testing internal state or private methods
    strategy = Strategy()
    strategy._cache = [1, 2, 3]
    assert strategy._calculate_sum() == 6
```

### Good Test
Testing public interfaces and behaviors:
```python
@pytest.mark.unit
def test_calculate_moving_average_with_valid_prices_returns_correct_value():
    # Good: testing public inputs and outputs
    strategy = Strategy()
    prices = [10.0, 15.0, 20.0]
    result = strategy.calculate_moving_average(prices, window=3)
    assert result == 15.0
```

## Mocking Patterns (pytest-mock)
Only mock external boundaries.

```python
@pytest.mark.integration
def test_fetch_market_data_uses_yfinance_api(mocker):
    # Mocking the external boundary (yfinance)
    mock_download = mocker.patch('yfinance.download')
    mock_download.return_value = create_mock_dataframe()
    
    service = MarketDataService()
    result = service.fetch_data("AAPL")
    
    mock_download.assert_called_once_with("AAPL")
    assert not result.empty
```

## Async Test Patterns (pytest-asyncio)
Use `@pytest.mark.asyncio` for coroutines.

```python
import pytest

@pytest.mark.asyncio
async def test_async_database_query_returns_expected_record():
    repo = PortfolioRepository()
    record = await repo.get_portfolio_by_id(1)
    assert record.id == 1
```

## Fixtures
Define shared setup in `tests/conftest.py` or locally. Keep them modular.

```python
import pytest

@pytest.fixture
def mock_db_session():
    session = create_test_session()
    yield session
    session.rollback()
```

## Parametrize Usage
Use `@pytest.mark.parametrize` for running the same test across multiple scenarios.

```python
import pytest

@pytest.mark.unit
@pytest.mark.parametrize("prices, window, expected", [
    ([10, 20, 30], 3, 20.0),
    ([1, 1, 1], 3, 1.0),
    ([100, 200], 2, 150.0)
])
def test_moving_average_various_windows(prices, window, expected):
    strategy = Strategy()
    assert strategy.calculate_moving_average(prices, window) == expected
```
