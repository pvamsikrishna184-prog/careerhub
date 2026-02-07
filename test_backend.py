import requests
import sys
import time

def test_backend():
    base_url = "http://127.0.0.1:8001"
    print(f"Testing backend at {base_url}...")
    
    try:
        # 0. Check Root & Ping
        print("0. Checking Root (GET /) and Ping (GET /ping)...")
        try:
            resp_root = requests.get(f"{base_url}/")
            print(f"   Root Status: {resp_root.status_code}")
            resp_ping = requests.get(f"{base_url}/ping")
            print(f"   Ping Status: {resp_ping.status_code}")
            print(f"   Ping Response: {resp_ping.json()}")
        except Exception as e:
            print(f"   Connection Logic Failed: {e}")
            return False

        # 1. Start Interview
        print("1. Starting Interview (POST /interview)...")
        response = requests.post(f"{base_url}/interview", json={"session_id": None})
        if response.status_code == 200:
            data = response.json()
            session_id = data.get("session_id")
            question = data.get("data", {}).get("question")
            print(f"   SUCCESS. Session ID: {session_id}")
            print(f"   Question: {question}")
            
            if not question:
                print("   ERROR: No question returned. Groq API might be failing.")
                # We won't block on this if session created, but it is a functional failure
                return False
                
            # 2. Answer Question
            print(f"2. Answering Question (POST /interview)...")
            answer_payload = {
                "session_id": session_id,
                "user_input": "I have 5 years of experience in Python and building scalable web applications."
            }
            response_ans = requests.post(f"{base_url}/interview", json=answer_payload)
            if response_ans.status_code == 200:
                data_ans = response_ans.json()
                next_q = data_ans.get("data", {}).get("question")
                scores = data_ans.get("data", {}).get("scores")
                print(f"   SUCCESS. Scores: {scores}")
                print(f"   Next Question: {next_q}")
                return True
            else:
                 print(f"   ERROR: Failed to submit answer. Status: {response_ans.status_code}")
                 print(f"   Response: {response_ans.text}")
                 return False

        else:
            print(f"   ERROR: Failed to start interview. Status: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"   EXCEPTION: {e}")
        return False

if __name__ == "__main__":
    if test_backend():
        print("\nBackend Verification PASSED")
        sys.exit(0)
    else:
        print("\nBackend Verification FAILED")
        sys.exit(1)
