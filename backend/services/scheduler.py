from apscheduler.schedulers.background import BackgroundScheduler

from database import SessionLocal
from services.market_data_service import MarketDataService

scheduler = BackgroundScheduler()


def sync_candles_job():
    db = SessionLocal()
    try:
        MarketDataService.fetch_and_store_candles(db, symbol="RELIANCE")
    finally:
        db.close()


def start_scheduler():
    scheduler.add_job(sync_candles_job, "interval", minutes=5, id="candles-sync", replace_existing=True)
    scheduler.start()
