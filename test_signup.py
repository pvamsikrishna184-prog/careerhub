import requests
import json

BASE_URL = "http://localhost:8002"

def test_signup():
    print("Testing Signup...")
    payload = {
        "email": "test@example.com",
        "password": "password123",
        "name": "Test User"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/signup", json=payload)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            print("Signup Success!")
        else:
            print("Signup Failed!")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_signup()
