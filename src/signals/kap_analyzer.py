import logging
import json
import time
import httpx
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class KAPAnalyzer:
    """Analyzes KAP disclosures using Gemini API."""

    def __init__(self, api_key: str, model: str = "gemini-1.5-flash"):
        self.api_key = api_key
        self.model = model
        self.client = httpx.Client(timeout=30.0)

    def analyze_disclosure(
        self, 
        company_name: str, 
        stock_code: str, 
        subject: str, 
        summary: str, 
        body_text: str
    ) -> Optional[Dict[str, Any]]:
        """
        Analyze a KAP disclosure and return a structured analysis dictionary.
        """
        if not self.api_key:
            logger.warning("Gemini API key is not configured. Skipping KAP analysis.")
            return None

        # Build prompt
        prompt = f"""
Sen bir Türk sermaye piyasası ve finans uzmanısın. Aşağıda paylaşılan KAP (Kamuyu Aydınlatma Platformu) bildirimini analiz et.
Görevin, bu bildirimin şirket hissesi üzerinde olası fiyat etkisini (olumlu/olumsuz/nötr), olay türünü, aciliyet derecesini ve kısa Türkçe özetini çıkarmaktır.

BİLDİRİM BİLGİLERİ:
Şirket: {company_name} ({stock_code})
Konu: {subject}
Özet Başlık: {summary}

BİLDİRİM METNİ:
{body_text[:4000]}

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

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        }

        retries = 3
        delay = 4.0
        response = None

        for attempt in range(retries):
            try:
                logger.info(f"Sending KAP disclosure for {stock_code} to Gemini ({self.model}) - attempt {attempt+1}/{retries}...")
                response = self.client.post(url, json=payload)
                
                if response.status_code == 429:
                    logger.warning(f"Gemini API rate limit (429) hit. Sleeping {delay}s...")
                    time.sleep(delay)
                    delay *= 2
                    continue
                
                response.raise_for_status()
                break
            except Exception as e:
                if attempt == retries - 1:
                    logger.error(f"Failed to analyze KAP disclosure via Gemini after {retries} attempts: {e}")
                    return None
                logger.warning(f"Attempt {attempt+1} failed: {e}. Retrying after {delay}s...")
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
                
            text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
            if not text:
                logger.error("Empty text returned from Gemini API candidates")
                return None

            analysis = json.loads(text.strip())
            logger.info(f"Successfully analyzed disclosure for {stock_code}: {analysis.get('sentiment')} ({analysis.get('impact_score')})")
            return analysis

        except Exception as e:
            logger.error(f"Failed to parse Gemini analysis response: {e}")
            return None
