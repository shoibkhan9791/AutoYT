import os, json
from google_auth_oauthlib.flow import InstalledAppFlow

scope = "".join(["https://", "www.", "googleapis", ".com/auth/youtube.upload"])
creds_data = json.loads(os.environ["YT_CLIENT_JSON"])

flow = InstalledAppFlow.from_client_config(
    creds_data,
    scopes=[scope],
    redirect_uri="http://localhost"
)
auth_url, _ = flow.authorization_url(access_type="offline", prompt="consent")
print("\n=== COPY THIS LINK ===\n")
print(auth_url)
