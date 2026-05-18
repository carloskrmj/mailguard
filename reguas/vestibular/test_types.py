import requests
import json
from sfmc_service import SalesforceMarketingCloudService

s = SalesforceMarketingCloudService()
s._authenticate()
endpoint = f"{s._rest_instance_url}/asset/v1/content/assettypes"
r = requests.get(endpoint, headers=s._get_auth_headers())
types = r.json().get('items', [])

with open("sfmc_types.txt", "w", encoding="utf-8") as f:
    for t in types:
        f.write(f"ID: {t.get('id')} - Name: {t.get('name')} - Display: {t.get('displayName')}\n")
