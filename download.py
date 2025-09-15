from flask import Flask, render_template
import pandas as pd
from datetime import datetime
import json
import requests
import urllib3
from io import StringIO

# -------- CONFIG --------
CIRCLE_ID = "MH"
SSA_ID = "MHCHA"
COOKIE_FILE = "cookies.json"
# ------------------------

def load_cookies(cookie_file):
    with open(cookie_file, "r") as f:
        cookies = json.load(f)
    cookie_dict = {c['name']: c['value'] for c in cookies}
    return cookie_dict

def fetch_down_sites():
    url = f"https://cnmc.bsnl.co.in/reports/ssadown_details.php?bts_type=ALL&site_type=ALL&circle_id={CIRCLE_ID}&ssa_id={SSA_ID}"
   
    cookies = load_cookies(COOKIE_FILE)
    session = requests.Session()
    session.cookies.update(cookies)
    
    r = session.get(url, verify=False)
    
    if "Login" in r.text:
        print("⚠️ Session expired! Please login again and export fresh cookies.")
        return None

    # Extract table using pandas
    dfs = pd.read_html(StringIO(r.text))
    df = dfs[0]  # first table on page
    # Save raw data
    df.to_csv("test.csv", index=False)

    # Example: summarize by vendor
    #summary = df.groupby("VENDOR").size().reset_index(name="Down Count")
    #summary.to_excel("down_sites_summary.xlsx", index=False)

    print("✅ Report saved: down_sites_summary.xlsx")
    return df

if __name__ == "__main__":
    fetch_down_sites()
