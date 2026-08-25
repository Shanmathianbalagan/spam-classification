# ShieldGuard AI: LLM-Powered Spam Classification System

ShieldGuard AI is a lightweight spam classification web service that integrates a **FastAPI** backend with the **OpenAI GPT-4o Mini** model, records results and latency in a local **SQLite** database, and exposes an interactive, premium dark-themed frontend dashboard.

---

## 📁 Project Structure

```text
workspace/
├── app/
│   ├── config.py         # Loads environment configurations (.env)
│   ├── database.py       # Configures SQLite sessions and engine
│   ├── models.py         # Defines MessageLog SQLAlchemy schema
│   ├── schemas.py        # Input and output Pydantic schemas
│   ├── classifier.py     # Implements OpenAI completions and fallback rules
│   └── main.py           # Sets up FastAPI routes and serves static pages
├── static/
│   ├── index.html        # Interactive unified text analyzer dashboard UI
│   └── app.js            # Client-side state managers and API communication
├── tests/
│   └── test_classifier.py# Verification suite covering standard inputs and errors
├── .env                  # Project configuration (containing API Key)
├── requirements.txt      # List of Python dependencies
└── README.md             # This instruction documentation
```

---

## ⚡ Quick Start

Follow these simple steps in your terminal to start the application:

### 1. Install dependencies
```powershell
python -m pip install -r requirements.txt
```

### 2. Configure your OpenAI API Key
Open the [.env](file:///.env) file in the root directory and update it with your actual OpenAI key:
```ini
OPENAI_API_KEY=your-actual-api-key-here
```
*(If no API key is specified, the system will automatically run in local mock/fallback rules mode, allowing you to test all example behaviors offline).*

### 3. Run the evaluation test suite
Verify classification accuracy against the standard example test cases:
```powershell
python tests/test_classifier.py
```

### 4. Run the FastAPI development server
Launch the backend server:
```powershell
python -m uvicorn app.main:app --reload
```

### 5. Access the Web Dashboard
Navigate to the following address in your browser:
**[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**

project linkedIn link : https://lnkd.in/p/gKDwejRu
