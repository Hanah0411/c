# Prediction Form Implementation Guide

## Overview

A complete data input form has been implemented in the Banking ML Dashboard for making predictions about bank offer acceptance. The form includes all fields from the `bank.csv` dataset and automatically saves predictions to a SQLite database.

## Features

### ✅ Complete Form Implementation

1. **All Fields from bank.csv**:
   - Age (numeric input)
   - Job (dropdown: admin, blue-collar, entrepreneur, etc.)
   - Marital Status (dropdown: divorced, married, single)
   - Education (dropdown: primary, secondary, tertiary, unknown)
   - Default (radio buttons: yes/no)
   - Balance (numeric input)
   - Housing Loan (radio buttons: yes/no)
   - Personal Loan (radio buttons: yes/no)
   - Contact Type (dropdown: cellular, telephone, unknown)
   - Day (numeric input: 1-31)
   - Month (dropdown: jan-dec)
   - Duration (numeric input: seconds)
   - Campaign (numeric input: number of contacts)
   - Pdays (numeric input: days since last contact)
   - Previous (numeric input: previous contacts)
   - Previous Outcome (dropdown: failure, nonexistent, success, unknown)

2. **Form Validation**:
   - Required field validation
   - Input type validation (numeric fields)
   - Range validation (age: 18-100, day: 1-31)

3. **User Interface**:
   - Clean, modern Bootstrap-based design
   - Responsive layout
   - Clear field labels and placeholders
   - Submit button with loading states

### ✅ Machine Learning Integration

1. **Model Loading**:
   - Trained Decision Tree model loaded on API startup
   - Model preprocessing applied automatically
   - Feature encoding handled transparently

2. **Prediction Processing**:
   - Form data sent to `/predict` endpoint
   - All preprocessing steps applied (label encoding, etc.)
   - Prediction returned with probability and confidence

3. **Result Display**:
   - Clear prediction result (YES/NO)
   - Probability percentage
   - Confidence level (low/medium/high)
   - Color-coded alerts (green for YES, yellow for NO)

### ✅ Database Storage

1. **SQLite Database**:
   - Automatic database creation on first use
   - Database file: `predictions.db` in project root
   - Table: `predictions` with all input fields + prediction results

2. **Data Stored**:
   - All input field values
   - Prediction result (0 or 1)
   - Probability score
   - Confidence level
   - Automatic timestamp

3. **Database Functions**:
   - `init_database()`: Creates database and table
   - `save_prediction()`: Saves a prediction
   - `get_recent_predictions()`: Retrieves recent predictions
   - `get_prediction_stats()`: Gets statistics

## File Structure

```
app/
├── dashboard/
│   └── app.py              # Dashboard with prediction form
├── api/
│   └── main.py             # API endpoint with database saving
├── database.py              # SQLite database functions
├── config.py               # Configuration (includes DB_PATH)
└── models/
    └── decision_tree.py    # ML model
```

## Usage

### 1. Start the API Server

```bash
python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000
```

The API will:
- Load the trained model
- Initialize the SQLite database
- Be ready to accept prediction requests

### 2. Start the Dashboard

```bash
python app/dashboard/app.py
```

The dashboard will:
- Load at http://localhost:8050
- Display the prediction form
- Show all analytics and charts

### 3. Make a Prediction

1. Fill in the form fields with client information
2. Click "Submit Prediction"
3. View the prediction result:
   - Prediction: YES/NO
   - Probability: Percentage
   - Confidence: Low/Medium/High

### 4. Database Access

The prediction is automatically saved to `predictions.db`. You can query it:

```python
from app.database import get_recent_predictions, get_prediction_stats

# Get recent predictions
recent = get_recent_predictions(limit=10)
print(recent)

# Get statistics
stats = get_prediction_stats()
print(stats)
```

## Database Schema

```sql
CREATE TABLE predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    age INTEGER,
    job TEXT,
    marital TEXT,
    education TEXT,
    default_status TEXT,
    balance REAL,
    housing TEXT,
    loan TEXT,
    contact TEXT,
    day INTEGER,
    month TEXT,
    duration INTEGER,
    campaign INTEGER,
    pdays INTEGER,
    previous INTEGER,
    poutcome TEXT,
    prediction INTEGER,
    probability REAL,
    confidence TEXT,
    timestamp TEXT DEFAULT CURRENT_TIMESTAMP
);
```

## Docker Deployment

The database file will be created in the container. For persistence, mount a volume:

```yaml
volumes:
  - ./predictions.db:/app/predictions.db
```

## API Endpoint

### POST /predict

**Request Body:**
```json
{
  "age": 45,
  "job": "admin.",
  "marital": "married",
  "education": "secondary",
  "default": "no",
  "balance": 1000,
  "housing": "yes",
  "loan": "no",
  "contact": "unknown",
  "day": 5,
  "month": "may",
  "duration": 1000,
  "campaign": 1,
  "pdays": -1,
  "previous": 0,
  "poutcome": "unknown"
}
```

**Response:**
```json
{
  "prediction": 0,
  "probability": 0.4876,
  "confidence": "low"
}
```

The prediction is automatically saved to the database.

## Testing

### Test the Form Locally

1. Start API: `python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000`
2. Start Dashboard: `python app/dashboard/app.py`
3. Open http://localhost:8050
4. Fill form and submit
5. Check database: `sqlite3 predictions.db "SELECT * FROM predictions;"`

### Test Database Functions

```python
from app.database import init_database, save_prediction, get_recent_predictions

# Initialize
init_database()

# Save a test prediction
prediction_id = save_prediction(
    input_data={
        'age': 45,
        'job': 'admin.',
        'marital': 'married',
        # ... other fields
    },
    prediction=1,
    probability=0.75,
    confidence='high'
)

# Get recent predictions
recent = get_recent_predictions(limit=5)
print(recent)
```

## Error Handling

- Form validation errors are displayed to the user
- API connection errors are caught and displayed
- Database errors are logged but don't block predictions
- All errors are logged for debugging

## Security Notes

- Input validation on both client and server
- SQL injection protection via parameterized queries
- Error messages don't expose sensitive information

## Next Steps

1. Add prediction history view to dashboard
2. Add export functionality for predictions
3. Add filtering and search for predictions
4. Add prediction analytics charts

---

**Status**: ✅ Fully functional and ready for deployment

