import requests
from typing import Dict, Any

class XFlowService:
    def __init__(self):
        self.base_url = "https://api.xflow.com/v1"  # Replace with actual API URL
        self.api_key = "YOUR_API_KEY"

    def create_user(self, user_data: Dict[Any, Any]) -> Dict:
        endpoint = f"{self.base_url}/users"
        response = requests.post(
            endpoint,
            json=user_data,
            headers=self._get_headers()
        )
        return response.json()

    def update_business_verification(self, user_id: str, verification_data: Dict) -> Dict:
        endpoint = f"{self.base_url}/users/{user_id}/business-verification"
        response = requests.post(
            endpoint,
            json=verification_data,
            headers=self._get_headers()
        )
        return response.json()

    def update_owner_verification(self, user_id: str, owner_data: Dict) -> Dict:
        endpoint = f"{self.base_url}/users/{user_id}/owner-verification"
        response = requests.post(
            endpoint,
            json=owner_data,
            headers=self._get_headers()
        )
        return response.json()

    def update_bank_verification(self, user_id: str, bank_data: Dict) -> Dict:
        endpoint = f"{self.base_url}/users/{user_id}/bank-verification"
        response = requests.post(
            endpoint,
            json=bank_data,
            headers=self._get_headers()
        )
        return response.json()

    def _get_headers(self) -> Dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        } 