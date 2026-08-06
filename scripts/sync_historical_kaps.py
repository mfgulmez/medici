import json
import os
import asyncio
import time
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.market.adapters.kap_adapter import KAPAdapter
from src.signals.kap_analyzer import KAPAnalyzer
from src.core.config import load_config
import os


def run():
    print("Geçmiş KAP analizi başlatılıyor...")
    config_path = os.path.join("config", "settings.json")
    config = load_config(config_path)

    storage = SQLiteAdapter("data/medici.db")
    adapter = KAPAdapter()
    analyzer = KAPAnalyzer(
        api_key=config.kap.gemini_api_key, model="gemini-flash-latest"
    )

    # 1. Get existing indices from database
    existing = storage.get_kap_disclosures(limit=5000)
    existing_indices = {str(d.disclosure_index) for d in existing}
    print(f"Veritabanında önceden analiz edilmiş KAP sayısı: {len(existing_indices)}")

    # 2. Load raw JSON from today's data lake
    date_str = time.strftime("%Y-%m-%d")
    raw_path = os.path.join("data", "raw", "kap", f"{date_str}.json")
    if not os.path.exists(raw_path):
        print(f"Hata: {raw_path} bulunamadı!")
        return

    with open(raw_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 3. Filter unanalyzed disclosures that have stock codes
    to_analyze = []
    for item in data:
        idx = str(item.get("disclosureIndex"))
        if idx not in existing_indices:
            raw_codes = item.get("stockCodes")
            if raw_codes and raw_codes.strip():
                to_analyze.append(item)

    print(
        f"İçerisinde hisse kodu barındıran ve henüz ANALİZ EDİLMEMİŞ yeni KAP sayısı: {len(to_analyze)}"
    )

    if not to_analyze:
        print("Tüm bildirimler zaten analiz edilmiş. İşlem tamamlandı.")
        return

    from src.core.models import KAPDisclosure
    import uuid
    from datetime import datetime

    # 4. Process each new disclosure with a 4-second delay to respect API rate limits
    print("Tek tek analiz yapılıyor (Her işlem arası 4 saniye beklenecek)...")
    for i, item in enumerate(to_analyze):
        idx = int(item.get("disclosureIndex"))
        company_name = item.get("kapTitle") or item.get("memberTitle") or ""
        subject = item.get("subject") or ""
        summary = item.get("summary") or ""

        raw_codes = item.get("stockCodes") or ""
        stock_codes = [c.strip().upper() for c in raw_codes.split(",") if c.strip()]

        print(
            f"[{i + 1}/{len(to_analyze)}] Analiz ediliyor: {idx} - {company_name[:20]}..."
        )

        try:
            body_text = adapter.fetch_disclosure_body(idx)
            if body_text:
                analysis = analyzer.analyze_disclosure(
                    company_name=company_name,
                    stock_code=stock_codes[0] if stock_codes else "",
                    subject=subject,
                    summary=summary,
                    body_text=body_text,
                )

                if analysis:
                    publish_date_str = item.get("publishDate") or ""
                    try:
                        if " " in publish_date_str:
                            pub_dt = datetime.strptime(
                                publish_date_str, "%d.%m.%Y %H:%M:%S"
                            )
                        else:
                            pub_dt = datetime.fromisoformat(publish_date_str)
                    except Exception:
                        pub_dt = datetime.now()

                    disc = KAPDisclosure(
                        id=str(uuid.uuid4())[:12],
                        disclosure_index=idx,
                        stock_code=stock_codes[0] if stock_codes else "",
                        company_name=company_name,
                        subject=subject,
                        summary=summary,
                        publish_date=pub_dt,
                        disclosure_class=item.get("disclosureClass") or "ODA",
                        event_type=analysis.get("event_type") or "DIGER",
                        sentiment=analysis.get("sentiment") or "NEUTRAL",
                        impact_score=float(analysis.get("impact_score") or 0.0),
                        summary_tr=analysis.get("summary_tr") or "",
                        urgency=analysis.get("urgency") or "LOW",
                        is_processed=True,
                    )

                    storage.save_kap_disclosure(disc)
                    print(
                        f"  --> Başarılı! (Etki: {disc.impact_score}, Tür: {disc.sentiment})"
                    )
                else:
                    print(f"  --> Atlandı: Analiz boş döndü.")
            else:
                print(f"  --> Hata: KAP metni çekilemedi.")
        except Exception as e:
            print(f"  --> Hata oluştu: {e}")

        # API Limit koruması için bekle (Son eleman değilse)
        if i < len(to_analyze) - 1:
            time.sleep(4)

    print("\n--- TÜM GEÇMİŞ KAP BİLDİRİMLERİ BAŞARIYLA ANALİZ EDİLDİ ---")


if __name__ == "__main__":
    run()
