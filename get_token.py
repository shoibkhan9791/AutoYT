import os, urllib.parse

client_id = os.environ["YT_CLIENT_ID"].strip()
params = {
    "client_id": client_id,
    "redirect_uri": "http://localhost",
    "response_type": "code",
    "scope": "https://googleapis.com",
    "access_type": "offline",
    "prompt": "consent"
}
print("\n=== IS LINK KO COPY KARKE BROWSER MEIN KHOLEN ===\n")
print("https://google.com?" + urllib.parse.urlencode(params))
