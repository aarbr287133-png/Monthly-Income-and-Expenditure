import requests
import sys
import json
from datetime import datetime, date
from typing import Dict, Any

class IncomeTrackerAPITester:
    def __init__(self, base_url="https://income-tracker-22.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_transactions = []

    def run_test(self, name: str, method: str, endpoint: str, expected_status: int, data: Dict[Any, Any] = None, params: Dict[str, Any] = None) -> tuple:
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        if data:
            print(f"   Data: {json.dumps(data, indent=2, default=str)}")
        if params:
            print(f"   Params: {params}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)

            print(f"   Response Status: {response.status_code}")
            
            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2, default=str)}")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error Response: {json.dumps(error_data, indent=2)}")
                except:
                    print(f"   Error Response: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        return self.run_test("Root API Endpoint", "GET", "", 200)

    def test_get_categories(self):
        """Test getting expense categories"""
        return self.run_test("Get Expense Categories", "GET", "categories", 200)

    def test_create_income_transaction(self):
        """Test creating an income transaction"""
        transaction_data = {
            "date": "2024-08-15",
            "type": "income",
            "amount": 5000.00,
            "description": "Monthly salary payment"
        }
        success, response = self.run_test("Create Income Transaction", "POST", "transactions", 200, transaction_data)
        if success and 'id' in response:
            self.created_transactions.append(response['id'])
            return True, response
        return False, {}

    def test_create_expense_transaction(self):
        """Test creating an expense transaction with category"""
        transaction_data = {
            "date": "2024-08-15",
            "type": "expense",
            "category": "Food & Groceries",
            "amount": 150.75,
            "description": "Weekly grocery shopping"
        }
        success, response = self.run_test("Create Expense Transaction", "POST", "transactions", 200, transaction_data)
        if success and 'id' in response:
            self.created_transactions.append(response['id'])
            return True, response
        return False, {}

    def test_create_expense_without_category(self):
        """Test creating expense without category (should fail)"""
        transaction_data = {
            "date": "2024-08-15",
            "type": "expense",
            "amount": 100.00,
            "description": "Test expense without category"
        }
        return self.run_test("Create Expense Without Category (Should Fail)", "POST", "transactions", 400, transaction_data)

    def test_create_income_with_category(self):
        """Test creating income with category (should fail)"""
        transaction_data = {
            "date": "2024-08-15",
            "type": "income",
            "category": "Administration",
            "amount": 1000.00,
            "description": "Test income with category"
        }
        return self.run_test("Create Income With Category (Should Fail)", "POST", "transactions", 400, transaction_data)

    def test_get_all_transactions(self):
        """Test getting all transactions"""
        return self.run_test("Get All Transactions", "GET", "transactions", 200)

    def test_get_transactions_by_month(self):
        """Test getting transactions filtered by month"""
        params = {"year": 2024, "month": 8}
        return self.run_test("Get Transactions by Month", "GET", "transactions", 200, params=params)

    def test_get_single_transaction(self):
        """Test getting a single transaction by ID"""
        if not self.created_transactions:
            print("⚠️  No transactions created yet, skipping single transaction test")
            return False, {}
        
        transaction_id = self.created_transactions[0]
        return self.run_test("Get Single Transaction", "GET", f"transactions/{transaction_id}", 200)

    def test_get_nonexistent_transaction(self):
        """Test getting a non-existent transaction (should fail)"""
        fake_id = "non-existent-id"
        return self.run_test("Get Non-existent Transaction (Should Fail)", "GET", f"transactions/{fake_id}", 404)

    def test_update_transaction(self):
        """Test updating a transaction"""
        if not self.created_transactions:
            print("⚠️  No transactions created yet, skipping update test")
            return False, {}
        
        transaction_id = self.created_transactions[0]
        update_data = {
            "amount": 5500.00,
            "description": "Updated monthly salary payment"
        }
        return self.run_test("Update Transaction", "PUT", f"transactions/{transaction_id}", 200, update_data)

    def test_update_nonexistent_transaction(self):
        """Test updating a non-existent transaction (should fail)"""
        fake_id = "non-existent-id"
        update_data = {"amount": 100.00}
        return self.run_test("Update Non-existent Transaction (Should Fail)", "PUT", f"transactions/{fake_id}", 404, update_data)

    def test_monthly_statistics(self):
        """Test getting monthly statistics"""
        return self.run_test("Get Monthly Statistics", "GET", "statistics/monthly/2024/8", 200)

    def test_delete_transaction(self):
        """Test deleting a transaction"""
        if not self.created_transactions:
            print("⚠️  No transactions created yet, skipping delete test")
            return False, {}
        
        transaction_id = self.created_transactions.pop()  # Remove from list as we're deleting it
        return self.run_test("Delete Transaction", "DELETE", f"transactions/{transaction_id}", 200)

    def test_delete_nonexistent_transaction(self):
        """Test deleting a non-existent transaction (should fail)"""
        fake_id = "non-existent-id"
        return self.run_test("Delete Non-existent Transaction (Should Fail)", "DELETE", f"transactions/{fake_id}", 404)

    def run_all_tests(self):
        """Run all API tests in sequence"""
        print("🚀 Starting Income & Expenditure Tracker API Tests")
        print("=" * 60)

        # Test basic endpoints
        self.test_root_endpoint()
        self.test_get_categories()

        # Test transaction creation with validation
        self.test_create_income_transaction()
        self.test_create_expense_transaction()
        self.test_create_expense_without_category()  # Should fail
        self.test_create_income_with_category()     # Should fail

        # Test transaction retrieval
        self.test_get_all_transactions()
        self.test_get_transactions_by_month()
        self.test_get_single_transaction()
        self.test_get_nonexistent_transaction()     # Should fail

        # Test transaction updates
        self.test_update_transaction()
        self.test_update_nonexistent_transaction()  # Should fail

        # Test statistics
        self.test_monthly_statistics()

        # Test transaction deletion
        self.test_delete_transaction()
        self.test_delete_nonexistent_transaction()  # Should fail

        # Print final results
        print("\n" + "=" * 60)
        print(f"📊 API Test Results:")
        print(f"   Tests Run: {self.tests_run}")
        print(f"   Tests Passed: {self.tests_passed}")
        print(f"   Tests Failed: {self.tests_run - self.tests_passed}")
        print(f"   Success Rate: {(self.tests_passed/self.tests_run)*100:.1f}%")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All API tests passed!")
            return 0
        else:
            print("⚠️  Some API tests failed!")
            return 1

def main():
    tester = IncomeTrackerAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())