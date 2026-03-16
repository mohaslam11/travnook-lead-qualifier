"""
sheets_handler.py
-----------------
Handles saving processed lead results to Google Sheets
using a service account for authentication.
"""

import os
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Required OAuth scopes for Google Sheets + Drive
SCOPES = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

# Column headers for the output sheet
HEADERS = [
    "Name",
    "Email", 
    "Company",
    "Job Title",
    "Message",
    "Lead Score",
    "Priority",
    "Industry",
    "Business Need",
    "Recommended Action",
    "Reasoning",
    "Processed At"
]


def get_google_client():
    """
    Authenticate with Google Sheets API using service account credentials.
    
    Returns:
        Authenticated gspread client
        
    Raises:
        FileNotFoundError: If credentials file is not found
        Exception: If authentication fails
    """
    creds_path = os.getenv("GOOGLE_SHEETS_CREDENTIALS_PATH", "credentials.json")
    
    if not os.path.exists(creds_path):
        raise FileNotFoundError(
            f"Google credentials file not found at: {creds_path}\n"
            "Please follow the README setup instructions to create a service account."
        )
    
    creds = ServiceAccountCredentials.from_json_keyfile_name(creds_path, SCOPES)
    client = gspread.authorize(creds)
    return client


def prepare_row(lead: dict, result: dict) -> list:
    """
    Combine original lead data with AI analysis results into a single row.
    
    Args:
        lead: Original lead dictionary from CSV
        result: AI analysis result dictionary
        
    Returns:
        List of values ready to append to Google Sheets
    """
    return [
        lead.get("Name", ""),
        lead.get("Email", ""),
        lead.get("Company Name", ""),
        lead.get("Job Title", ""),
        lead.get("Message", ""),
        result.get("lead_score", 0),
        result.get("priority", "Cold"),
        result.get("industry", ""),
        result.get("business_need", ""),
        result.get("recommended_action", ""),
        result.get("reasoning", ""),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ]


def save_to_sheets(leads: list, results: list) -> str:
    """
    Save all processed leads and AI results to Google Sheets.
    Creates a new sheet if it doesn't exist, clears and rewrites if it does.
    
    Args:
        leads: List of original lead dictionaries from CSV
        results: List of AI analysis result dictionaries
        
    Returns:
        URL of the Google Sheet as a string
        
    Raises:
        Exception: On authentication or write failure
    """
    sheet_name = os.getenv("GOOGLE_SHEET_NAME", "TravNook Lead Qualification")
    
    client = get_google_client()
    
    # Try to open existing sheet, create new one if not found
    try:
        spreadsheet = client.open(sheet_name)
        worksheet = spreadsheet.sheet1
        worksheet.clear()  # Clear old data before writing fresh results
    except gspread.SpreadsheetNotFound:
        spreadsheet = client.create(sheet_name)
        worksheet = spreadsheet.sheet1
        # Share with anyone who has the link so team can view easily
        spreadsheet.share(None, perm_type="anyone", role="reader")
    
    # Write bold headers in row 1
    worksheet.append_row(HEADERS)
    
    # Write all lead rows
    rows = []
    for lead, result in zip(leads, results):
        row = prepare_row(lead, result)
        rows.append(row)
    
    if rows:
        worksheet.append_rows(rows)
    
    # Return the full URL for display in terminal
    return f"https://docs.google.com/spreadsheets/d/{spreadsheet.id}"
