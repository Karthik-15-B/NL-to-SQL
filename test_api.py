"""
Test script for NL to SQL API endpoints
Run this script to verify all APIs are working correctly
"""

import requests
import json

BASE_URL = "http://127.0.0.1:5000"

def test_health():
    """Test health endpoint"""
    print("\n" + "="*50)
    print("TEST 1: Health Check")
    print("="*50)
    try:
        response = requests.get(f"{BASE_URL}/api/health", timeout=10)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_add_transaction():
    """Test adding a transaction"""
    print("\n" + "="*50)
    print("TEST 2: Add Transaction")
    print("="*50)
    try:
        data = {
            "beneficiary": "Test User",
            "amount": 1000.50,
            "date": "2025-12-03",
            "time": "10:30:00",
            "method": "UPI",
            "notes": "Test transaction"
        }
        response = requests.post(
            f"{BASE_URL}/api/add-transaction",
            json=data,
            timeout=10
        )
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_get_transactions():
    """Test getting all transactions"""
    print("\n" + "="*50)
    print("TEST 3: Get Transactions")
    print("="*50)
    try:
        response = requests.get(f"{BASE_URL}/api/transactions", timeout=10)
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Number of transactions: {len(data.get('transactions', []))}")
        if data.get('transactions'):
            print(f"Latest transaction: {data['transactions'][0]}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_nl_to_sql():
    """Test NL to SQL conversion with Groq"""
    print("\n" + "="*50)
    print("TEST 4: NL to SQL (Groq LLM)")
    print("="*50)
    try:
        data = {"text": "show all transactions"}
        response = requests.post(
            f"{BASE_URL}/api/query",
            json=data,
            timeout=30
        )
        print(f"Status: {response.status_code}")
        result = response.json()
        print(f"Generated SQL: {result.get('sql', 'N/A')}")
        print(f"Rows returned: {len(result.get('rows', []))}")
        if result.get('error'):
            print(f"❌ Error: {result['error']}")
            return False
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_nl_to_sql_complex():
    """Test more complex NL queries"""
    print("\n" + "="*50)
    print("TEST 5: Complex NL to SQL Query")
    print("="*50)
    try:
        data = {"text": "show total amount of all transactions"}
        response = requests.post(
            f"{BASE_URL}/api/query",
            json=data,
            timeout=30
        )
        print(f"Status: {response.status_code}")
        result = response.json()
        print(f"Generated SQL: {result.get('sql', 'N/A')}")
        print(f"Result: {result.get('rows', [])}")
        if result.get('error'):
            print(f"❌ Error: {result['error']}")
            return False
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    print("\n" + "#"*60)
    print("# NL to SQL API Test Suite")
    print("#"*60)
    
    results = []
    
    results.append(("Health Check", test_health()))
    results.append(("Add Transaction", test_add_transaction()))
    results.append(("Get Transactions", test_get_transactions()))
    results.append(("NL to SQL (Groq)", test_nl_to_sql()))
    results.append(("Complex NL Query", test_nl_to_sql_complex()))
    
    print("\n" + "="*60)
    print("TEST RESULTS SUMMARY")
    print("="*60)
    
    all_passed = True
    for name, passed in results:
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{name}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "="*60)
    if all_passed:
        print("🎉 ALL TESTS PASSED!")
    else:
        print("⚠️ SOME TESTS FAILED - Check the output above")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
