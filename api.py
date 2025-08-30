from datetime import date, timedelta, datetime
import json
import pandas as pd
from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import pytz

# Reuse existing logic
from main import get_stock_data_json
from calc_rsi import calculate_rsi

app = FastAPI(title="RSI Catcher API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],  # React default ports
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



def get_last_full_trading_day():
    """
    Calculates the start and end date for the most recent full trading day,
    accounting for weekends, holidays, and Indian market hours.

    Returns:
        A dictionary with the start and end date strings.
    """
    # You must maintain an accurate list of stock market holidays.
    # This is a sample list for 2025 for the Indian market (NSE/BSE).
    market_holidays = {
        date(2025, 1, 26),   # Republic Day
        date(2025, 3, 14),   # Holi
        date(2025, 4, 18),   # Good Friday
        date(2025, 5, 1),    # Maharashtra Day
        date(2025, 8, 15),   # Independence Day
        date(2025, 10, 2),   # Mahatma Gandhi Jayanti
        date(2025, 10, 21),  # Diwali
        date(2025, 12, 25),  # Christmas
    }

    # Define the timezone for the market (India Standard Time)
    ist = pytz.timezone('Asia/Kolkata')
    now_ist = datetime.now(ist)

    # Indian stock market closes at 3:30 PM IST.
    market_close_hour = 15
    market_close_minute = 30

    # Determine the starting point for our search.
    # If the market hasn't closed for the day yet, the last complete
    # trading day was yesterday. Otherwise, it could be today.
    if now_ist.hour < market_close_hour or \
       (now_ist.hour == market_close_hour and now_ist.minute < market_close_minute):
        # Market is still open, so start searching from the previous day.
        current_date = now_ist.date() - timedelta(days=1)
    else:
        # Market is closed, so today is the most recent potential trading day.
        current_date = now_ist.date()

    # Loop backwards from `current_date` to find the first valid trading day.
    while True:
        # A trading day cannot be a Saturday (weekday() == 5) or Sunday (weekday() == 6).
        if current_date.weekday() >= 5:
            current_date -= timedelta(days=1)
            continue
        
        # A trading day cannot be a registered market holiday.
        if current_date in market_holidays:
            current_date -= timedelta(days=1)
            continue
        
        # If the code reaches here, it means `current_date` is a valid trading day.
        break

    # To fetch data for this single day, set it as the start_date.
    start_date = current_date.strftime("%d-%m-%Y")
    
    # IMPORTANT: Many APIs consider the `end_date` as exclusive (up to, but not including).
    # To get all data for `current_date`, you should set `end_date` to the *next day*.
    end_date = (current_date + timedelta(days=1)).strftime("%d-%m-%Y")

    return {"start_date": start_date, "end_date": end_date}

@app.get("/get-stock-data")
def get_stock_data(symbol: str = Query(..., description="Stock symbol without suffix, e.g., INFY"),
                   interval: str = Query(..., description="Interval such as 15m, 60m, 1d")):
    try:
        # Use last 2 days up to tomorrow to capture today's trading fully
        # start_date = (date.today() - timedelta(days=1)).strftime("%d-%m-%Y")
        # end_date = (date.today() + timedelta(days=2)).strftime("%d-%m-%Y")
        date_range = get_last_full_trading_day()
    
        start_date = date_range["start_date"]
        end_date = date_range["end_date"]

        raw_json = get_stock_data_json(
            stock_symbol=symbol,
            start_date_str=start_date,
            end_date_str=end_date,
            interval=interval
        )

        data = json.loads(raw_json)
        if isinstance(data, dict) and "error" in data:
            return JSONResponse(status_code=400, content=data)

        df = pd.DataFrame(data)
        # Ensure proper types and ordering
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.sort_values('timestamp', inplace=True)

        df = calculate_rsi(df, window=14)

        # Add local timezone field (IST for India)
        ist_tz = pytz.timezone('Asia/Kolkata')
        df['localTime'] = df['timestamp'].dt.tz_convert(ist_tz).dt.strftime('%Y-%m-%d %H:%M:%S %Z')

        # Return full OHLCV plus RSI per interval
        response = json.loads(df.to_json(orient='records', date_format='iso'))
        return JSONResponse(content=response)

    except Exception as e:
        return JSONResponse(status_code=500, content={
            "error": "Internal Server Error",
            "message": str(e)
        })

#uvicorn api:app --host 0.0.0.0 --port 8000
