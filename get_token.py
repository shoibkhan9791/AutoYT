import os, json, urllib.parse
from google_auth_oauthlib.flow import InstalledAppFlow

scope = "".join(["https://", "www.", "googleapis", ".com/auth/youtube.upload"])
creds_data = json.loads(os.environ["YT_CLIENT_JSON"])
auth_url = os.environ["YT_AUTH_URL"].strip()

code = urllib.parse.parse_qs(urllib.parse.urlparse(auth_url).query)["code"][0]
flow = InstalledAppFlow.from_client_config(creds_data, scopes=[scope], redirect_uri="http://localhost")
flow.fetch_token(code=code)

print("\n=== AAPKA REFRESH TOKEN ===\n")
print(flow.credentials.refresh_token)
