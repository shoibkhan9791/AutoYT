import os, urllib.parse

u1 = "".join(["https://", "www.", "googleapis", ".com/auth/youtube.upload"])
u2 = "".join(["https://", "accounts.", "google", ".com/o/oauth2/v2/auth?"])

params = {
    "client_id": os.environ["YT_CLIENT_ID"].strip(),
    "redirect_uri": "http://localhost",
    "response_type": "code",
    "scope": u1,
    "access_type": "offline",
    "prompt": "consent"
}
print("\n=== COPY THIS LINK ===\n")
print(u2 + urllib.parse.urlencode(params))
