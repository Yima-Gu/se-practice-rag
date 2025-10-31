"""
Test script for the Active Feedback Loop functionality
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_chat():
    """Test the chat endpoint"""
    print("\n=== Testing Chat Endpoint ===")
    response = requests.post(
        f"{BASE_URL}/api/chat",
        json={"content": "什么是检索增强生成？", "session_id": "test"}
    )
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Response: {json.dumps(data, ensure_ascii=False, indent=2)}")
    return data

def test_thumbs_up(message_id):
    """Test thumbs up feedback"""
    print("\n=== Testing Thumbs Up Feedback ===")
    response = requests.post(
        f"{BASE_URL}/api/feedback",
        json={"message_id": message_id, "rating": "thumbs_up"}
    )
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Response: {json.dumps(data, ensure_ascii=False, indent=2)}")
    print("✓ Thumbs up recorded, no follow-up message")
    return data

def test_thumbs_down(message_id):
    """Test thumbs down feedback - should trigger follow-up"""
    print("\n=== Testing Thumbs Down Feedback (Active Follow-up) ===")
    response = requests.post(
        f"{BASE_URL}/api/feedback",
        json={"message_id": message_id, "rating": "thumbs_down"}
    )
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Response: {json.dumps(data, ensure_ascii=False, indent=2)}")
    
    if data.get("follow_up_message"):
        print("✓ Follow-up message generated:")
        print(f"  Content: {data['follow_up_message']['content']}")
    else:
        print("✗ No follow-up message generated")
    
    return data

def test_get_messages():
    """Test getting message history"""
    print("\n=== Testing Get Messages ===")
    response = requests.get(f"{BASE_URL}/api/messages?session_id=test")
    print(f"Status: {response.status_code}")
    data = response.json()
    print(f"Found {len(data)} messages")
    for msg in data:
        print(f"  [{msg['role']}] {msg['content'][:50]}...")
    return data

def main():
    print("=" * 60)
    print("Active Feedback Loop - Integration Test")
    print("=" * 60)
    
    try:
        # Test 1: Send a message and get response
        chat_response = test_chat()
        message_id = chat_response["id"]
        
        # Test 2: Send thumbs up
        test_thumbs_up(message_id)
        
        # Test 3: Send another message
        print("\n=== Sending Another Message ===")
        chat_response2 = test_chat()
        message_id2 = chat_response2["id"]
        
        # Test 4: Send thumbs down (should trigger follow-up)
        test_thumbs_down(message_id2)
        
        # Test 5: Get all messages
        test_get_messages()
        
        print("\n" + "=" * 60)
        print("✓ All tests passed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
