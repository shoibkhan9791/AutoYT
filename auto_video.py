import os, json, asyncio, textwrap
import google.generativeai as genai
import edge_tts
from moviepy.editor import ColorClip, TextClip, CompositeVideoClip, AudioFileClip
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

genai.configure(api_key=os.environ["GEMINI_API_KEY"].strip())
model = genai.GenerativeModel("gemini-1.5-flash")

prompt = """
Ek viral YouTube Shorts (35-45 seconds) ke liye Hindi script likho.
Topic: Psychology facts, life motivation, ya dil ko chhoone wali gehri baatein.
Sirf JSON format mein jawab do (bina kisi extra text ke):
{
  "title": "Catchy Hindi/Hinglish Title #shorts #viral",
  "description": "Video description with hashtags #shorts #motivation #facts",
  "tags": ["shorts", "hindi facts", "motivation", "viral"],
  "script": "Bolne ke liye poori Hindi script (lagbhag 70-85 shabd, aasan aur asardar bhasha mein)"
}
"""
response = model.generate_content(prompt)
raw_text = response.text.strip().removeprefix("```json").removesuffix("```").strip()
data = json.loads(raw_text)

async def make_voice():
    communicate = edge_tts.Communicate(data["script"], "hi-IN-MadhurNeural")
    await communicate.save("voice.mp3")

asyncio.run(make_voice())

audio = AudioFileClip("voice.mp3")
duration = audio.duration + 0.5

bg = ColorClip(size=(1080, 1920), color=(15, 20, 35), duration=duration)
wrapped_text = "\n".join(textwrap.wrap(data["script"], width=28))

txt = TextClip(
    wrapped_text,
    fontsize=58,
    color="white",
    font="DejaVu-Sans-Bold",
    method="caption",
    size=(950, None),
    align="center"
).set_position("center").set_duration(duration)

video = CompositeVideoClip([bg, txt]).set_audio(audio)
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
upload_req = youtube.videos().insert(part="snippet,status", body=request_body, media_body=media)
res = upload_req.execute()
print("SUCCESS! Video Uploaded. Video ID:", res["id"])
