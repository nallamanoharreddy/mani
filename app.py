from flask import Flask, render_template
import pandas as pd
from datetime import datetime
import json
import requests
import urllib3
from io import StringIO

urllib3.disable_warnings()

# -------- CONFIG --------
CIRCLE_ID = "MH"
SSA_ID = "MHCHA"
COOKIE_FILE = "cookies.json"
CSV_FILE = "test.csv"
# ------------------------

app = Flask(__name__)
    
@app.route('/')

def index():
    
    # Load and prepare data
    data = pd.read_csv(CSV_FILE)
    data_main = data[['SDCA', 'VENDOR', 'OUTSRC NAME', 'SITE TYPE', 'BTS IP ID', 'BTS TYPE', 'BTS NAME', 'DOWN SINCE', 'FAULT TYPE']].copy()
    # Add current timestamp (no microseconds) using .loc
    current_time = pd.to_datetime(datetime.now().replace(microsecond=0))
    data_main.loc[:, "Timestamp"] = current_time
    
    # Convert 'DOWN SINCE' to datetime using .loc (assigning the result back)
    data_main.loc[:, "DOWN SINCE"] = pd.to_datetime(
        data_main["DOWN SINCE"], format="%Y-%m-%d %H:%M:%S", errors='coerce'
     )

    # Calculate duration using .loc
    data_main.loc[:, "Duration"] = data_main["Timestamp"] - data_main["DOWN SINCE"]

    def format_duration(td):
        if pd.isnull(td):
            return "Invalid"
        days = td.days
        hours, remainder = divmod(td.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        return f"{days}d {hours:02d}h {minutes:02d}m"

    data_main.loc[:, "Formatted Duration"] = data_main["Duration"].apply(format_duration)

    # Group summaries
    total_outages = len(data_main)
    unique_vendors = data_main["VENDOR"].nunique()
    unique_outsrc = data_main["OUTSRC NAME"].nunique()
    unique_btswise = data_main["SITE TYPE"].nunique()
    saturation_count = data_main[data_main['SITE TYPE'].str.strip().str.lower() == 'saturation'].shape[0]
    ip_count = data_main[data_main['SITE TYPE'].str.strip().str.lower() == 'ip'].shape[0]
    over_7_days_count = data_main[data_main['Duration'] > pd.Timedelta(days=7)].shape[0]
    over_3_days_count = data_main[data_main['Duration'] > pd.Timedelta(days=3)].shape[0]-over_7_days_count
    print(saturation_count)
    def bucket_duration(td):
        hours = td.total_seconds() / 3600 if pd.notnull(td) else 0
        if hours <= 2:
            return "0-2 hours"
        elif hours <= 24:
            return "2hr - 1 Day"
        elif hours <= 72 and hours <=168:
            return "1-3 Day"
        elif hours >= 72 and hours <=168:
            return " More than 3 Days"
        else:
            return " More than 7 Days"

    # Avoid SettingWithCopyWarning by using .loc
    
    data_main.loc[:, "Duration Bucket"] = data_main["Duration"].apply(bucket_duration)


    duration_summary = data_main.groupby("Duration Bucket").size().reset_index(name="Count")
    duration_bucket_count = duration_summary.shape[0]

    # Details per vendor
    vendor_summary = (
        data_main.groupby("VENDOR")
        .size().reset_index(name="Down Count")
        .sort_values(by="Down Count", ascending=False)
    )
    vendor_details = {
        vendor: data_main[data_main["VENDOR"] == vendor][["BTS NAME", "BTS IP ID", "Formatted Duration"]].to_dict(orient="records")
        for vendor in vendor_summary["VENDOR"]
    }

    # Details per OUTSRC
 # Details per OUTSRC
    outsrc_summary = (
        data_main.groupby("OUTSRC NAME")
        .size().reset_index(name="Down Count")
        .sort_values(by="Down Count", ascending=False)
    )


    outsrc_details = {
        outsrc: data_main[data_main["OUTSRC NAME"] == outsrc][["BTS NAME", "BTS IP ID", "Formatted Duration"]].to_dict(orient="records")
        for outsrc in outsrc_summary["OUTSRC NAME"]
    }
    # SITE WISE SUMMARY
    sitewise_summary = (
        data_main.groupby("SITE TYPE")
        .size().reset_index(name="Down Count")
        .sort_values(by="Down Count", ascending=False)
    )
    sitewise_details = {
        sitewise: data_main[data_main["SITE TYPE"] == sitewise][["BTS NAME", "BTS IP ID", "Formatted Duration"]].to_dict(orient="records")
        for sitewise in sitewise_summary["SITE TYPE"]
    }
    # Vendor + BTS TYPE
    vendor_bts_summary = (
        data_main.groupby(["VENDOR", "BTS TYPE"])
        .size().reset_index(name="Down Count")
        .sort_values(by="Down Count", ascending=False)
    )
    vendor_bts_details = {
        f"{row['VENDOR']}|{row['BTS TYPE']}": data_main[
            (data_main["VENDOR"] == row["VENDOR"]) &
            (data_main["BTS TYPE"] == row["BTS TYPE"])
        ][["BTS NAME", "BTS IP ID", "Formatted Duration"]].to_dict(orient="records")
        for _, row in vendor_bts_summary.iterrows()
    }

    # Duration bucket details
    duration_bucket_details = {
        bucket: data_main[data_main["Duration Bucket"] == bucket][["BTS NAME", "BTS IP ID", "Formatted Duration"]].to_dict(orient="records")
        for bucket in duration_summary["Duration Bucket"]
    }
    
    return render_template("index.html",
        total_outages=total_outages,
        unique_vendors=unique_vendors,
        unique_outsrc=unique_outsrc,
        unique_btswise=unique_btswise,
        duration_bucket_count=duration_bucket_count,
        saturation_count=saturation_count,
        ip_count=ip_count,
        over_3_days_count=over_3_days_count,
        over_7_days_count=over_7_days_count,

        vendor_summary=vendor_summary.to_dict(orient="records"),
        outsrc_summary=outsrc_summary.to_dict(orient="records"),
        sitewise_summary=sitewise_summary.to_dict(orient="records"),
        vendor_bts_summary=vendor_bts_summary.to_dict(orient="records"),
        duration_summary=duration_summary.to_dict(orient="records"),

        vendor_details=vendor_details,
        outsrc_details=outsrc_details,
        sitewise_details=sitewise_details,
        vendor_bts_details=vendor_bts_details,
        duration_bucket_details=duration_bucket_details
    )
    

if __name__ == '__main__':
    app.run(debug=True)

