#!/usr/bin/env python
"""
QuickBooks Authentication Test Script
Run this to verify your credentials work
"""
import requests
import base64
import json

# ============================================
# REPLACE THESE WITH YOUR ACTUAL CREDENTIALS
# ============================================
CLIENT_ID = 'AB2QYtQSC6ZHgJOzBw62jG7eMSpC24cW0gniM4NsOa9xVWFeKJ'
CLIENT_SECRET = 'bMFT29P82Bwemgf37Hxih0IA3JkTdPFEtwRBb9hV'
REDIRECT_URI = 'http://localhost:8000/quickbooks/callback/'

def test_credentials():
    """Test if credentials are valid"""
    print("=" * 70)
    print("QUICKBOOKS CREDENTIALS TEST")
    print("=" * 70)
    
    print(f"\n📋 Testing with:")
    print(f"  Client ID: {CLIENT_ID[:15]}... (length: {len(CLIENT_ID)})")
    print(f"  Client Secret: {'*' * 10} (length: {len(CLIENT_SECRET)})")
    print(f"  Redirect URI: {REDIRECT_URI}")
    print(f"  Environment: Sandbox")
    
    # Create Basic Auth header
    auth_string = f"{CLIENT_ID}:{CLIENT_SECRET}"
    auth_bytes = auth_string.encode('utf-8')
    auth_base64 = base64.b64encode(auth_bytes).decode('utf-8')
    
    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json',
        'Authorization': f'Basic {auth_base64}',
    }
    
    # Test with a dummy code - this will fail but tells us if credentials work
    data = {
        'grant_type': 'authorization_code',
        'code': 'test_code_12345',
        'redirect_uri': REDIRECT_URI,
    }
    
    print("\n🔄 Sending test request to QuickBooks...")
    
    try:
        response = requests.post(
            'https://sandbox-quickbooks.api.intuit.com/oauth2/v1/tokens/bearer',
            headers=headers,
            data=data,
            timeout=10
        )
        
        print(f"\n📊 Response:")
        print(f"  Status Code: {response.status_code}")
        print(f"  Response: {response.text[:200]}")
        
        # Interpret the result
        if response.status_code == 400:
            try:
                error_data = response.json()
                error = error_data.get('error', '')
                error_desc = error_data.get('error_description', '')
                
                if error == 'invalid_grant':
                    print("\n✅✅✅ SUCCESS! Your credentials are VALID!")
                    print("   The 'invalid_grant' error is EXPECTED because we used a test code.")
                    print("   This means your Client ID and Client Secret are correct!")
                    print("\n📌 Next step: Try the connection in your browser.")
                    return True
                else:
                    print(f"\n⚠️ Unexpected error: {error} - {error_desc}")
                    return False
            except:
                print("\n⚠️ Could not parse error response")
                return False
                
        elif response.status_code == 401:
            print("\n❌❌❌ FAILED! Your credentials are INVALID.")
            print("\n🔍 Possible reasons:")
            print("  1. You're using Production credentials instead of Sandbox")
            print("  2. The Client Secret is incomplete (click 'Show' to get full secret)")
            print("  3. There are extra spaces or hidden characters in the copied values")
            print("  4. The app is not configured for OAuth 2.0")
            print("\n📌 Fix:")
            print("  1. Go to: https://developer.intuit.com/app/developer/dashboard")
            print("  2. Click on your app 'VGAL'")
            print("  3. Click 'Keys and Credentials'")
            print("  4. In the DEVELOPMENT section, copy the Client ID")
            print("  5. Click 'Show' and copy the Client Secret")
            print("  6. Update this script and try again")
            return False
        else:
            print(f"\n⚠️ Unexpected status code: {response.status_code}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"\n❌ Network error: {str(e)}")
        return False

if __name__ == '__main__':
    test_credentials()