# Google Classroom Grades Exporter

Python script to export your Google Classroom grades to a CSV file.

---

## Requirements

- Python 3.8+
- Google account with Classroom access

---

## Installation

```bash
pip install --upgrade google-api-python-client google-auth-httplib2 google-auth-oauthlib
pip install pytest coverage
```

---

## Google Cloud Setup (Step by Step)

### 1. Create a project

1. Go to: https://console.cloud.google.com/
2. At the top, select project -> **New Project**
3. Set a name (example: `classroom-export`)
4. Click **Create**

---

### 2. Enable Google Classroom API

1. Go to **APIs & Services -> Library**
2. Search for: `Google Classroom API`
3. Click **Enable**

---

### 3. Configure OAuth Consent Screen

1. Go to **APIs & Services -> OAuth consent screen**
2. Select:
   **User Type: Internal** (recommended if only you will use the script)
3. Fill:
   - App name -> `Classroom Export`
   - User support email -> your email
   - Developer contact -> your email
4. Click **Save and Continue** (default options are fine)

---

### 4. Create OAuth credentials

1. Go to **APIs & Services -> Credentials**
2. Click **Create Credentials -> OAuth Client ID**
3. Application type:
   **Desktop App**
4. Name: `local-script`
5. Click **Create**

---

### 5. Download credentials

1. Click **Download JSON**
2. Rename the file to:

```bash
credentials.json
```

3. Place it in the project root

---

## Run

```bash
python app.py
```

---

### First run

- A browser window will open automatically
- Sign in with your Google account
- Accept the requested permissions

Generated file:

```bash
classroom_grades.csv
```

---

## Important notes

- This script uses read-only scopes
- It only accesses your own courses/submissions
- A `token.json` file is created after login

---

## Troubleshooting

### Reset authentication

```bash
rm token.json
python app.py
```

---

## Tests and coverage

### Run unit tests

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

### Run with `pytest`

```bash
python3 -m pytest -q
```

### Coverage report

```bash
python3 -m coverage run -m pytest -q
python3 -m coverage report -m
```

Current total coverage is ~97%.

