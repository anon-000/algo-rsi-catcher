import pandas as pd
import yfinance as yf
from datetime import datetime, date, timedelta
import json

def get_stock_data_json(stock_symbol: str, start_date_str: str, end_date_str: str, interval: str) -> str:
    """
    Fetches historical stock data from Yahoo Finance. This version is robustly
    designed to handle column name inconsistencies and invalid date ranges.

    Args:
        stock_symbol (str): The stock symbol (e.g., "INFY", "RELIANCE").
        start_date_str (str): The start date in 'dd-mm-yyyy' format.
        end_date_str (str): The end date in 'dd-mm-yyyy' format.
        interval (str): The data interval (e.g., "15m", "1d").

    Returns:
        str: A JSON string with the historical data or a clear error message.
    """
    try:
        start_date_obj = datetime.strptime(start_date_str, "%d-%m-%Y").date()
        end_date_obj = datetime.strptime(end_date_str, "%d-%m-%Y").date()

        if start_date_obj > date.today():
            return json.dumps({
                "error": "Invalid Date Range",
                "message": f"The start date '{start_date_str}' is in the future. Data is only available for past dates."
            }, indent=4)

        full_symbol = f"{stock_symbol}.NS"
        df = yf.download(
            tickers=full_symbol,
            start=start_date_obj.strftime('%Y-%m-%d'),
            end=end_date_obj.strftime('%Y-%m-%d'),
            interval=interval,
            progress=False
        )

        if df.empty:
            return json.dumps({
                "error": "No Data Found",
                "message": f"No trading data was found for '{stock_symbol}' in the specified date range. This can happen if markets were closed or data is not yet available."
            }, indent=4)

        df.reset_index(inplace=True)
        df.rename(columns={'index': 'Timestamp', 'Date': 'Timestamp', 'Datetime': 'Timestamp'}, inplace=True)

        cleaned_columns = []
        for col in df.columns:
            if isinstance(col, tuple):
                cleaned_columns.append(col[0].lower())
            else:
                cleaned_columns.append(str(col).lower())

        df.columns = cleaned_columns

        required_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume']

        if not all(col in df.columns for col in required_cols):
             return json.dumps({
                "error": "Data Processing Error",
                "message": "The downloaded data is missing expected columns (Open, High, Low, Close, Volume)."
            }, indent=4)

        df = df[required_cols]
        df.columns = ['Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume']

        return df.to_json(orient='records', date_format='iso', indent=4)

    except Exception as e:
        return json.dumps({"error": "An Unexpected Error Occurred", "message": str(e)}, indent=4)

# --- Main execution block ---
if __name__ == "__main__":

    # Set the start date to two days ago.
    start_date = date.today() - timedelta(days=2)
    
    # ** THE KEY FIX **
    # Set the end date to TOMORROW to ensure you get all data for TODAY.
    end_date = date.today() + timedelta(days=1)

    start_date_string = start_date.strftime("%d-%m-%Y")
    end_date_string = end_date.strftime("%d-%m-%Y")

    print(f"Fetching 15-minute data for INFY from {start_date_string} up to {end_date_string}...")

    stock_data_json = get_stock_data_json(
        stock_symbol="INFY",
        start_date_str=start_date_string,
        end_date_str=end_date_string,
        interval="15m"
    )

    file_name = "results.json"
    with open(file_name, 'w') as f:
        f.write(stock_data_json)

    try:
        data = json.loads(stock_data_json)
        if isinstance(data, dict) and 'error' in data:
            print(f"An error occurred: {data.get('message', 'No details provided.')}")
            print(f"Error details saved to {file_name}.")
        else:
            print(f"Successfully fetched data and saved it to {file_name}")
    except json.JSONDecodeError:
        print("An unknown error occurred, and the response was not valid JSON.")