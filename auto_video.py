import os, json, asyncio, textwrap, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from google import genai
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())

prompt = """
Ek viral YouTube Shorts (35-45 seconds) ke liye Hinglish (Hindi in English letters) script likho.
Topic: Psychology facts, life motivation, ya dil ko chhoone wali gehri baatein.
Sirf valid JSON format mein jawab do (bina kisi extra text ya markdown ke):
{
  "title": "Catchy Hinglish Title #shorts #viral",
  "description": "Video description with hashtags #shorts #motivation #facts",
  "tags": ["shorts", "hindi facts", "motivation", "viral"],
  "script": "Bolne aur screen par dikhane ke liye Hinglish script (70-80 shabd, aasan aur asardar)"
}
"""

data = None
for model_id in ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-4-hydrogen"]:
    try:
        response = client.models.generate_content(model=model_id, contents=prompt)
        if response and response.text:
            raw_text = response.text.strip().removeprefix("```json").removesuffix("```").strip()
            data = json.loads(raw_text)
            break
    except Exception as e:
        print(f"Model {model_id} skipped:", e)

if not data:
    fallbacks = [
        {
            "title": "Zindagi Badalne Wali 3 Kadvi Sachai #shorts #motivation",
            "description": "Life changing psychology facts in Hindi #shorts #viral #motivation",
            "tags": ["shorts", "motivation", "psychology facts", "hindi"],
            "script": "Zindagi ki teen kadvi sachai jo har kisi ko samajhni chahiye. Pehli, jo log aapke samne sabse zyada meetha bolte hain, aksar wahi peeth peeche aapki burai karte hain. Doosri, jab aapka waqt bura hota hai toh aapki apni parchhai bhi saath chhod deti hai. Aur teesri, log aapki mehnat nahi balki sirf aapki kamyabi dekhte hain. Isliye khamoshi se mehnat karte raho."
        },
        {
            "title": "Psychology Ke 3 Gazab Facts Jo Aapko Pata Hone Chahiye #shorts #facts",
            "description": "Amazing human psychology facts #shorts #viral #facts",
            "tags": ["shorts", "psychology", "facts", "hindi facts"],
            "script": "Human psychology ke teen gazab facts jo aapko zaroor pata hone chahiye. Number ek, jo log der raat tak jagte hain unka dimaag aam logon ke muqable zyada creative hota hai. Number do, agar koi insaan chhoti chhoti baaton par gussa ho jata hai toh use pyaar aur apnapan ki sabse zyada zaroorat hoti hai. Number teen, kisi bhi aadat ko banane mein sirf ikkis din lagte hain."
        }
    ]
    data = random.choice(fallbacks)

async def make_voice():
    communicate = edge_tts.Communicate(data["script"], "hi-IN-MadhurNeural")
    await communicate.save("voice.mp3")

asyncio.run(make_voice())

audio = AudioFileClip("voice.mp3")
duration = audio.duration + 0.5

img = Image.new("RGB", (1080, 1920), color=(15, 20, 35))
draw = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
except Exception:
    font = ImageFont.load_default()

wrapped = "\n".join(textwrap.wrap(data["script"], width=28))
draw.multiline_text((540, 960), wrapped, fill=(255, 255, 255), font=font, anchor="mm", align="center", spacing=18)

video = ImageClip(np.array(img)).set_duration(duration).set_audio(audio)
video.write_videofile("short.mp4", fps=24, codec="libx264", audio_codec="aac")

creds_info = json.loads(os.environ["YT_CLIENT_JSON"])
client_data = creds_info.get("web") or creds_info.get("installed")

creds = Credentials(
    token=None,
    refresh_token=os.environ["YT_REFRESH_TOKEN"].strip(),
    token_uri="".join(["https://", "oauth2.", "googleapis", ".com/token"]),
    client_id=client_data["client_id"],
    client_secret=client_data["client_secret"]
)

youtube = build("youtube", "v3", credentials=creds)
request_body = {
    "snippet": {
        "title": data["title"][:95],
        "description": data["description"],
        "tags": data["tags"],
        "categoryId": "22"
    },
    "status": {"privacyStatus": "public"}
}

media = MediaFileUpload("short.mp4", chunksize=-1, resumable=True)
res = youtube.videos().insert(part="snippet,status", body=request_body, media_body=media).execute()
print("SUCCESS! Video Uploaded. Video ID:", res["id"])
