import pandas as pd
import json

def calculate_rsi(data: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    """
    Calculates the Relative Strength Index (RSI) for a given DataFrame.

    Args:
        data (pd.DataFrame): DataFrame with a 'close' price column, sorted by time.
        window (int): The period for the RSI calculation (standard is 14).

    Returns:
        pd.DataFrame: The original DataFrame with an added 'rsi' column.
    """
    # 1. Calculate the price change from the previous period.
    delta = data['close'].diff(1)

    # 2. Separate the price changes into gains (positive changes) and losses (negative changes).
    # We use .abs() on loss to make the values positive.
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    # 3. Calculate the Exponentially Weighted Moving Average (EWMA) for gains and losses.
    # This is the standard method for smoothing the RSI.
    # 'com' stands for 'center of mass', com = window - 1 is standard for RSI.
    avg_gain = gain.ewm(com=window - 1, min_periods=window).mean()
    avg_loss = loss.ewm(com=window - 1, min_periods=window).mean()

    # 4. Calculate the Relative Strength (RS).
    rs = avg_gain / avg_loss

    # 5. Calculate the RSI.
    rsi = 100 - (100 / (1 + rs))

    # Add the calculated RSI values to the DataFrame.
    data['rsi'] = rsi

    return data

# --- Main execution block ---
if __name__ == "__main__":
    file_name = "results.json"
    try:
        # 1. Load the data from the JSON file.
        with open(file_name, 'r') as f:
            data_from_file = json.load(f)

        # Check if the file contains an error message or is empty.
        if not data_from_file or (isinstance(data_from_file, dict) and 'error' in data_from_file):
            print(f"Error: The file '{file_name}' contains an error or no data. Cannot calculate RSI.")
        else:
            # 2. Convert the loaded data into a pandas DataFrame.
            df = pd.DataFrame(data_from_file)

            # 3. Prepare the DataFrame for calculation.
            # Convert 'timestamp' column to a proper datetime object.
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            # Sort the DataFrame by timestamp to ensure calculations are sequential.
            df.sort_values('timestamp', inplace=True)

            print("--- Data loaded successfully. Calculating RSI... ---\n")

            # 4. Calculate the RSI with the standard 14-period window.
            df_with_rsi = calculate_rsi(df, window=14)

            # 5. Export per-interval RSI time series to JSON for plotting.
            export_df = df_with_rsi[["timestamp", "rsi"]].copy()
            rsi_json = export_df.to_json(orient='records', date_format='iso', indent=4)
            with open("rsi.json", "w") as out_file:
                out_file.write(rsi_json)
            print("Saved per-interval RSI to rsi.json")


    except FileNotFoundError:
        print(f"Error: The file '{file_name}' was not found. Please run the data-fetching script first.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")