from __future__ import print_function
import os.path
import base64
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from dotenv import load_dotenv
import os

load_dotenv()
SPREADSHEET_ID = os.getenv("SHEET_ID")
if not SPREADSHEET_ID:
    raise ValueError("Please set the SHEET_ID environment variable in .env file.")
# Scopes for Gmail (read) + Sheets (edit)
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/spreadsheets'
]

# TODO: Replace with your Google Sheet ID
RANGE = "Sheet1!A:D"  # Date, From, Subject, Snippet

def main():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    # Gmail service
    gmail = build("gmail", "v1", credentials=creds)
    # Sheets service
    sheets = build("sheets", "v4", credentials=creds)

    # Fetch 5 latest unread emails
    results = gmail.users().messages().list(userId="me", labelIds=["INBOX"], maxResults=5).execute()
    messages = results.get("messages", [])

    values = []
    for msg in messages:
        msg_data = gmail.users().messages().get(userId="me", id=msg["id"]).execute()
        headers = msg_data["payload"]["headers"]
        
        subject = sender = date = ""
        for h in headers:
            if h["name"] == "Subject":
                subject = h["value"]
            if h["name"] == "From":
                sender = h["value"]
            if h["name"] == "Date":
                date = h["value"]

        # Snippet (short preview)
        snippet = msg_data.get("snippet", "")

        values.append([date, sender, subject, snippet])

    if values:
        body = {"values": values}
        sheets.spreadsheets().values().append(
            spreadsheetId=SPREADSHEET_ID,
            range=RANGE,
            valueInputOption="RAW",
            body=body
        ).execute()
        print("Logged emails to Google Sheets!")

if __name__ == "__main__":
    main()
