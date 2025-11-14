"""Example script showing how to use the Banking ML API."""
import requests
import json

# API base URL
API_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint."""
    print("Testing health endpoint...")
    response = requests.get(f"{API_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_root():
    """Test root endpoint."""
    print("Testing root endpoint...")
    response = requests.get(f"{API_URL}/")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()

def test_prediction():
    """Test prediction endpoint."""
    print("Testing prediction endpoint...")
    
    # Example client data
    client_data = {
        "age": 30,
        "job": "admin",
        "marital": "married",
        "education": "university.degree",
        "default": "no",
        "housing": "yes",
        "loan": "no",
        "contact": "cellular",
        "month": "may",
        "day_of_week": "mon",
        "duration": 300,
        "campaign": 1,
        "pdays": 999,
        "previous": 0,
        "poutcome": "unknown",
        "emp_var_rate": -1.8,
        "cons_price_idx": 93.918,
        "cons_conf_idx": -36.4,
        "euribor3m": 4.857,
        "nr_employed": 5191.0
    }
    
    response = requests.post(
        f"{API_URL}/predict",
        json=client_data,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"Error: {response.text}")
    print()

def test_batch_prediction():
    """Test batch prediction endpoint."""
    print("Testing batch prediction endpoint...")
    
    clients_data = {
        "data": [
            {
                "age": 30,
                "job": "admin",
                "marital": "married",
                "education": "university.degree",
                "default": "no",
                "housing": "yes",
                "loan": "no",
                "contact": "cellular",
                "month": "may",
                "day_of_week": "mon",
                "duration": 300,
                "campaign": 1,
                "pdays": 999,
                "previous": 0,
                "poutcome": "unknown"
            },
            {
                "age": 45,
                "job": "technician",
                "marital": "single",
                "education": "high.school",
                "default": "no",
                "housing": "no",
                "loan": "no",
                "contact": "telephone",
                "month": "jun",
                "day_of_week": "tue",
                "duration": 150,
                "campaign": 2,
                "pdays": 999,
                "previous": 0,
                "poutcome": "unknown"
            }
        ]
    }
    
    response = requests.post(
        f"{API_URL}/predict/batch",
        json=clients_data,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"Error: {response.text}")
    print()

def test_metrics():
    """Test metrics endpoint."""
    print("Testing metrics endpoint...")
    response = requests.get(f"{API_URL}/metrics")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print(f"Error: {response.text}")
    print()

if __name__ == "__main__":
    print("=" * 50)
    print("Banking ML API Examples")
    print("=" * 50)
    print()
    
    try:
        test_health()
        test_root()
        test_prediction()
        test_batch_prediction()
        test_metrics()
        
        print("=" * 50)
        print("All tests completed!")
        print("=" * 50)
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to API.")
        print("Make sure the API is running on http://localhost:8000")
    except Exception as e:
        print(f"Error: {e}")

