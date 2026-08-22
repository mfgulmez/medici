import json
from unittest.mock import MagicMock, patch

import httpx

from src.signals.kap_analyzer import KAPAnalyzer


def test_kap_analyzer_no_api_key():
    analyzer = KAPAnalyzer(api_key="")
    result = analyzer.analyze_disclosure(
        "Test A.S.", "TST", "Subject", "Summary", "Body text"
    )
    assert result is None


@patch.object(httpx.Client, "post")
def test_kap_analyzer_success(mock_post):
    analyzer = KAPAnalyzer(api_key="secret-key")

    mock_resp_data = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "event_type": "TEMETTÜ",
                                    "sentiment": "BULLISH",
                                    "impact_score": 0.85,
                                    "summary_tr": "Şirket %50 temettü dağıtacağını açıkladı.",
                                    "urgency": "HIGH",
                                }
                            )
                        }
                    ]
                }
            }
        ]
    }
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = mock_resp_data
    mock_post.return_value = mock_response

    result = analyzer.analyze_disclosure(
        "Test A.S.", "TST", "Temettü Kararı", "Özet", "Detay metin"
    )

    assert result is not None
    assert result["event_type"] == "TEMETTÜ"
    assert result["sentiment"] == "BULLISH"
    assert result["impact_score"] == 0.85
    assert result["urgency"] == "HIGH"
    mock_post.assert_called_once()


@patch("time.sleep", return_value=None)
@patch.object(httpx.Client, "post")
def test_kap_analyzer_rate_limit_retry(mock_post, mock_sleep):
    analyzer = KAPAnalyzer(api_key="secret-key")

    mock_rate_limit = MagicMock()
    mock_rate_limit.status_code = 429

    mock_success = MagicMock()
    mock_success.status_code = 200
    mock_success.json.return_value = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": '{"event_type": "DIGER", "sentiment": "NEUTRAL", "impact_score": 0.1, "summary_tr": "Test summary", "urgency": "LOW"}'
                        }
                    ]
                }
            }
        ]
    }

    mock_post.side_effect = [mock_rate_limit, mock_success]

    result = analyzer.analyze_disclosure("Test A.S.", "TST", "Subj", "Sum", "Body")
    assert result is not None
    assert result["sentiment"] == "NEUTRAL"
    assert mock_post.call_count == 2
    mock_sleep.assert_called_once_with(4.0)


@patch("time.sleep", return_value=None)
@patch.object(httpx.Client, "post")
def test_kap_analyzer_retry_exhausted(mock_post, mock_sleep):
    analyzer = KAPAnalyzer(api_key="secret-key")

    mock_post.side_effect = httpx.NetworkError("Network down")

    result = analyzer.analyze_disclosure("Test A.S.", "TST", "Subj", "Sum", "Body")
    assert result is None
    assert mock_post.call_count == 3


@patch("time.sleep", return_value=None)
@patch.object(httpx.Client, "post")
def test_kap_analyzer_http_error_status(mock_post, mock_sleep):
    analyzer = KAPAnalyzer(api_key="secret-key")
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "500 Server Error", request=MagicMock(), response=mock_response
    )
    mock_post.return_value = mock_response

    result = analyzer.analyze_disclosure("Test A.S.", "TST", "Subj", "Sum", "Body")
    assert result is None


@patch.object(httpx.Client, "post")
def test_kap_analyzer_empty_candidates(mock_post):
    analyzer = KAPAnalyzer(api_key="secret-key")
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"candidates": []}
    mock_post.return_value = mock_response

    result = analyzer.analyze_disclosure("Test A.S.", "TST", "Subj", "Sum", "Body")
    assert result is None


@patch.object(httpx.Client, "post")
def test_kap_analyzer_empty_text(mock_post):
    analyzer = KAPAnalyzer(api_key="secret-key")
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": ""}]}}]
    }
    mock_post.return_value = mock_response

    result = analyzer.analyze_disclosure("Test A.S.", "TST", "Subj", "Sum", "Body")
    assert result is None


@patch.object(httpx.Client, "post")
def test_kap_analyzer_invalid_json(mock_post):
    analyzer = KAPAnalyzer(api_key="secret-key")
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": "Not a JSON string"}]}}]
    }
    mock_post.return_value = mock_response

    result = analyzer.analyze_disclosure("Test A.S.", "TST", "Subj", "Sum", "Body")
    assert result is None
