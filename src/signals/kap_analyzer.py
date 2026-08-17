import json
import logging
import re
import threading
import time
from typing import Any

import httpx
import jsonschema

logger = logging.getLogger(__name__)


class TokenBucketRateLimiter:
    """Token bucket rate limiter for API call throttling."""

    def __init__(self, rate: float = 0.5, burst: int = 5):
        self.rate = rate
        self.burst = burst
        self._tokens = float(burst)
        self._last_refill = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self, timeout: float = 30.0) -> bool:
        deadline = time.monotonic() + timeout
        while True:
            with self._lock:
                self._refill()
                if self._tokens >= 1.0:
                    self._tokens -= 1.0
                    return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(min(1.0 / self.rate, max(0.01, deadline - time.monotonic())))

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self.burst, self._tokens + elapsed * self.rate)
        self._last_refill = now


def _sanitize_disclosure_text(text: str, max_length: int = 4000) -> str:
    """Sanitize KAP disclosure text before LLM prompt injection."""
    text = text[:max_length]
    text = re.sub(r"```[\s\S]*?```", "[code block removed]", text)
    injection_patterns = [
        r"(?i)ignore\s+(all\s+)?previous\s+instructions?",
        r"(?i)you\s+are\s+now\s+a",
        r"(?i)system\s*:\s*",
        r"(?i)assistant\s*:\s*",
        r"(?i)forget\s+(everything|all)",
    ]
    for pattern in injection_patterns:
        text = re.sub(pattern, "[filtered]", text)
    return text.strip()


_ANALYSIS_SCHEMA = {
    "type": "object",
    "required": ["event_type", "sentiment", "impact_score", "summary_tr", "urgency"],
    "properties": {
        "event_type": {
            "type": "string",
            "enum": [
                "SIPARIS",
                "TEMETTÜ",
                "BIRLESME",
                "YONETIM_DEGISIKLIGI",
                "FIYAT_ISTIKRARI",
                "SERMAYE_ARTIRIMI",
                "DAVA",
                "DIGER",
            ],
        },
        "sentiment": {"type": "string", "enum": ["BULLISH", "BEARISH", "NEUTRAL"]},
        "impact_score": {"type": "number", "minimum": 0.0, "maximum": 1.0},
        "summary_tr": {"type": "string", "maxLength": 500},
        "urgency": {"type": "string", "enum": ["HIGH", "MEDIUM", "LOW"]},
    },
    "additionalProperties": False,
}


def _validate_analysis(analysis: dict[Any, Any]) -> dict[Any, Any] | None:
    """Validate LLM output against expected schema."""
    try:
        jsonschema.validate(analysis, _ANALYSIS_SCHEMA)
        analysis["impact_score"] = max(0.0, min(1.0, float(analysis["impact_score"])))
        return analysis
    except jsonschema.ValidationError as e:
        logger.warning(f"LLM output failed schema validation: {e.message}")
        return None


KAP_ANALYSIS_PROMPT_TEMPLATE = """
Sen bir Türk sermaye piyasası ve finans uzmanısın. Aşağıda paylaşılan KAP (Kamuyu Aydınlatma Platformu) bildirimini analiz et.
Görevin, bu bildirimin şirket hissesi üzerinde olası fiyat etkisini (olumlu/olumsuz/nötr), olay türünü, aciliyet derecesini ve kısa Türkçe özetini çıkarmaktır.

BİLDİRİM BİLGİLERİ:
Şirket: {company_name} ({stock_code})
Konu: {subject}
Özet Başlık: {summary}

BİLDİRİM METNİ:
{body_text}

KURALLAR:
1. "event_type" şu değerlerden biri olmalıdır: "SIPARIS", "TEMETTÜ", "BIRLESME", "YONETIM_DEGISIKLIGI", "FIYAT_ISTIKRARI", "SERMAYE_ARTIRIMI", "DAVA", "DIGER".
2. "sentiment" şu değerlerden biri olmalıdır: "BULLISH" (fiyatı yükseltebilecek olumlu gelişme), "BEARISH" (fiyatı düşürebilecek olumsuz gelişme), "NEUTRAL" (nötr/etkisiz gelişme).
3. "impact_score" 0.0 ile 1.0 arasında bir ondalık sayı olmalıdır (etki büyüklüğü).
4. "summary_tr" bildirimin en fazla 2-3 cümlelik çok net bir Türkçe özeti olmalıdır.
5. "urgency" şu değerlerden biri olmalıdır: "HIGH", "MEDIUM", "LOW".
6. Yanıtını SADECE geçerli bir JSON objesi olarak dön. Başka hiçbir açıklama, markdown işareti veya ek metin ekleme.

JSON Formatı:
{{
  "event_type": "EVENT_TYPE_VALUE",
  "sentiment": "SENTIMENT_VALUE",
  "impact_score": 0.85,
  "summary_tr": "Özet metni buraya",
  "urgency": "URGENCY_VALUE"
}}
"""


class KAPAnalyzer:
    """Analyzes KAP disclosures using Gemini API."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-flash-latest",
        client: httpx.Client | None = None,
    ):
        self.api_key = api_key
        self.model = model
        self.client = client
        self._rate_limiter = TokenBucketRateLimiter(rate=0.5, burst=3)

    def analyze_disclosure(
        self,
        company_name: str,
        stock_code: str,
        subject: str,
        summary: str,
        body_text: str,
    ) -> dict[str, Any] | None:
        """
        Analyze a KAP disclosure and return a structured analysis dictionary.
        """
        if not self.api_key:
            logger.warning("Gemini API key is not configured. Skipping KAP analysis.")
            return None

        if not self._rate_limiter.acquire(timeout=60.0):
            logger.warning("Gemini rate limiter timeout. Skipping analysis.")
            return None

        # Build prompt
        prompt = KAP_ANALYSIS_PROMPT_TEMPLATE.format(
            company_name=company_name,
            stock_code=stock_code,
            subject=subject,
            summary=summary,
            body_text=_sanitize_disclosure_text(body_text),
        )

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }

        retries = 3
        delay = 4.0
        headers = {"x-goog-api-key": self.api_key}
        if self.client:
            return self._execute_request(
                self.client, url, payload, headers, retries, delay, stock_code
            )
        else:
            with httpx.Client(timeout=30.0) as client:
                return self._execute_request(
                    client, url, payload, headers, retries, delay, stock_code
                )

    def _execute_request(
        self,
        client: httpx.Client,
        url: str,
        payload: dict[Any, Any],
        headers: dict[Any, Any],
        retries: int,
        delay: float,
        stock_code: str,
    ) -> dict[str, Any] | None:
        response = None
        for attempt in range(retries):
            try:
                logger.info(
                    f"Sending KAP disclosure for {stock_code} to Gemini ({self.model}) - attempt {attempt + 1}/{retries}..."
                )
                response = client.post(url, json=payload, headers=headers)

                if response.status_code == 429:
                    logger.warning(
                        f"Gemini API rate limit (429) hit. Sleeping {delay}s..."
                    )
                    time.sleep(delay)
                    delay *= 2
                    continue

                response.raise_for_status()
                break
            except Exception as e:
                if attempt == retries - 1:
                    logger.error(
                        f"Failed to analyze KAP disclosure via Gemini after {retries} attempts: {e}"
                    )
                    return None
                logger.warning(
                    f"Attempt {attempt + 1} failed: {e}. Retrying after {delay}s..."
                )
                time.sleep(delay)
                delay *= 2

        if not response or response.status_code != 200:
            return None

        try:
            resp_data = response.json()
            # Extract content text
            candidates = resp_data.get("candidates", [])
            if not candidates:
                logger.error("No candidates returned from Gemini API")
                return None

            text = (
                candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
            )
            if not text:
                logger.error("Empty text returned from Gemini API candidates")
                return None

            analysis = json.loads(text.strip())
            analysis = _validate_analysis(analysis)
            if analysis is None:
                return None
            logger.info(
                f"Successfully analyzed disclosure for {stock_code}: {analysis.get('sentiment')} ({analysis.get('impact_score')})"
            )
            return analysis

        except Exception as e:
            logger.error(f"Failed to parse Gemini analysis response: {e}")
            return None
