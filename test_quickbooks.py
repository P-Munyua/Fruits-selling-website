#!/usr/bin/env python
import requests
import base64

# Replace with your NEW app's credentials
CLIENT_ID = 'AB2QYtQSC6ZHgJOzBw62jG7eMSpC24cW0gniM4NsOa9xVWFeKJ'  # From the new app
CLIENT_SECRET = '2gz0xpFgNyhYB0aULs117Ixf3VsSVdbEHYs4b7f9'  # From the new app
REDIRECT_URI = 'http://localhost:8000/quickbooks/callback/'

print("=" * 60)
print("TESTING NEW QUICKBOOKS APP CREDENTIALS")
print("=" * 60)

# Create Basic Auth header
auth_string = f"{CLIENT_ID}:{CLIENT_SECRET}"
auth_bytes = auth_string.encode('utf-8')
auth_base64 = base64.b64encode(auth_bytes).decode('utf-8')

headers = {
    'Content-Type': 'application/x-www-form-urlencoded',
    'Accept': 'application/json',
    'Authorization': f'Basic {auth_base64}',
}

data = {
    'grant_type': 'authorization_code',
    'code': 'test_code',
    'redirect_uri': REDIRECT_URI,
}

print(f"\n📋 Testing with:")
print(f"  Client ID: {CLIENT_ID[:15]}... (length: {len(CLIENT_ID)})")
print(f"  Client Secret: {CLIENT_SECRET[:8]}... (length: {len(CLIENT_SECRET)})")
print(f"  Redirect URI: {REDIRECT_URI}")

print("\n🔄 Sending test request...")

response = requests.post(
    'https://sandbox-quickbooks.api.intuit.com/oauth2/v1/tokens/bearer',
    headers=headers,
    data=data,
    timeout=10
)

print(f"\n📊 Response Status: {response.status_code}")
print(f"📄 Response Body: {response.text}")

if response.status_code == 400 and 'invalid_grant' in response.text:
    print("\n✅✅✅ SUCCESS! Your credentials are VALID!")
    print("The 'invalid_grant' error is expected and means your credentials worked.")
    print("Now try the connection in your Django app.")
elif response.status_code == 401:
    print("\n❌❌❌ FAILED! Your credentials are INVALID.")
    print("""
    This means the new app's credentials are also failing.
    
    Possible issues:
    1. The app is not fully created/saved
    2. You're copying from Production instead of Development
    3. The app needs to be approved (unlikely for sandbox)
    
    Try:
    1. Wait 2-3 minutes for the app to be fully provisioned
    2. Double-check you're in the Development section
    3. Try using the OAuth Playground to test first
    """)
else:
    print(f"\n⚠️ Unexpected response: {response.status_code}")