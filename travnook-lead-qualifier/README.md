# TravNook — AI Lead Qualification System

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat&logo=python)
![Groq](https://img.shields.io/badge/Groq-Llama%203.3-orange?style=flat)
![Google Sheets](https://img.shields.io/badge/Google%20Sheets-Export-green?style=flat&logo=googlesheets)
![Rich](https://img.shields.io/badge/UI-Rich%20Terminal-purple?style=flat)

An AI-powered automation system that reads incoming sales leads from a CSV file, analyzes each one using Groq's Llama 3.3 LLM, scores them 0–100, and saves the results to Google Sheets — replacing manual lead review for the TravNook sales team.

---

## How It Works

```
leads.csv → Python reads each row → Groq AI analyzes → Lead scored + categorized → Saved to Google Sheets
```

---

## Tech Stack

| Tool | Purpose |
|------|---------|
| Python 3.10+ | Core language |
| Groq API (Llama 3.3-70b) | AI lead analysis |
| pandas | CSV reading |
| gspread + oauth2client | Google Sheets integration |
| rich | Beautiful terminal UI |
| python-dotenv | Environment variable management |

---

## Project Structure

```
travnook-lead-qualifier/
├── main.py               # Entry point — runs the full pipeline
├── ai_analyzer.py        # Groq AI prompt logic & lead scoring
├── sheets_handler.py     # Google Sheets write integration
├── leads.csv             # Input leads file (25 sample leads included)
├── requirements.txt      # Python dependencies
├── .env.example          # Environment variable template
├── .gitignore            # Ignores .env and credentials.json
└── README.md             # This file
```

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/mohaslam11/travnook-lead-qualifier.git
cd travnook-lead-qualifier
```

### 2. Create and activate a virtual environment (recommended)

```bash
python -m venv venv

# Mac/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Get your free Groq API key

1. Go to [https://console.groq.com](https://console.groq.com)
2. Sign up for a free account
3. Navigate to **API Keys** → **Create API Key**
4. Copy the key

### 5. Set up Google Sheets credentials

1. Go to [https://console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project (or use existing)
3. Enable **Google Sheets API** and **Google Drive API**
4. Go to **IAM & Admin → Service Accounts** → Create a service account
5. Download the JSON key file
6. Rename it to `credentials.json` and place it in the project root folder

### 6. Configure your environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your values:

```
GROQ_API_KEY=your_actual_groq_api_key_here
GOOGLE_SHEETS_CREDENTIALS_PATH=credentials.json
GOOGLE_SHEET_NAME=TravNook Lead Qualification
```

### 7. Run the system

```bash
python main.py
```

---

## Example Output

```
┌─────────────────────────────────────────────────────┐
│  TravNook — AI Lead Qualification System            │
│  Powered by Groq AI (Llama 3.3-70b)                │
└─────────────────────────────────────────────────────┘

✓ Loaded 25 leads from leads.csv

Analyzing Sarah Johnson...  ████████████████  3/25

╭─ Lead 1/25 ──────────────────────────────────────╮
│  Sarah Johnson  •  BrightCorp International       │
│  Score    92/100    🔥 HOT                        │
│  Industry   Corporate Travel                      │
│  Need       Enterprise-wide travel management     │
│  Action     Schedule discovery call this week     │
│  Strong signals: senior title, 200+ employees...  │
╰───────────────────────────────────────────────────╯
```

---

## Notes

- Google Sheets export is optional — the system runs fully without it
- Leads are processed one at a time with a 0.5s delay to respect API rate limits
- All results are sorted by score (highest first) in the summary table

---

## Author

**Mohammed Aslam**  
Technical Assessment — TravNook Travel & Tourism  
[linkedin.com/in/mohaslam](https://linkedin.com/in/mohaslam) | [github.com/mohaslam11](https://github.com/mohaslam11)
