import os, json, asyncio, textwrap, urllib.parse, urllib.request, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from google import genai
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips, CompositeAudioClip, afx
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())

# Har din in 3 categories mein se ek par video banega
chosen_theme = random.choice([
    "Islamic moral story / Sabr aur Shukr ki dil chhoone wali seekh",
    "Deep life motivation aur kamyabi ki emotional kahani",
    "Human psychology ke gehre aur hairat-angez facts"
])

prompt = f"""
Ek viral YouTube Shorts (35-45 seconds) ke liye 4 scenes ki kahani likho.
Topic Category: {chosen_theme}

Zaroori Niyam:
1. 'hindi_text' SHUDDH DEVANAGARI HINDI mein likho (jaise: गज़ब, ज़िंदगी, सब्र, इंसान) taaki voiceover bilkul sahi aur natural bole.
2. Har scene ke liye 'image_prompt' English mein likho: "3d pixar animation style, cinematic golden lighting, emotional atmosphere, ultra detailed, 8k, no text"
3. Sirf valid JSON format mein jawab do:
{{
  "title": "Catchy Hindi/Hinglish Title #shorts #viral",
  "description": "Video description with hashtags #shorts #motivation #islamic #psychology #hindi",
  "tags": ["shorts", "hindi motivation", "islamic story", "psychology facts", "viral"],
  "scenes": [
    {{"hindi_text": "पहली लाइन हिंदी में...", "image_prompt": "3d pixar animation style scene 1 description in English"}},
    {{"hindi_text": "दूसरी लाइन हिंदी में...", "image_prompt": "3d pixar animation style scene 2 description in English"}},
    {{"hindi_text": "तीसरी लाइन हिंदी में...", "image_prompt": "3d pixar animation style scene 3 description in English"}},
    {{"hindi_text": "चौथी लाइन हिंदी में...", "image_prompt": "3d pixar animation style scene 4 description in English"}}
  ]
}}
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
    data = {
        "title": "सब्र का फल और ज़िंदगी की सबसे बड़ी सीख #shorts #motivation #islamic",
        "description": "Heart touching animated story in Hindi #shorts #motivation #viral",
        "tags": ["shorts", "motivation", "hindi story", "islamic", "psychology"],
        "scenes": [
            {"hindi_text": "जब ज़िंदगी में चारों तरफ़ अंधेरा दिखे, तो समझ लेना सुबह होने वाली है।", "image_prompt": "3d pixar animation style peaceful night desert with glowing crescent moon and warm lantern light, cinematic"},
            {"hindi_text": "सब्र करने वालों के साथ ऊपर वाला खुद होता है, बस वक़्त का इंतज़ार करो।", "image_prompt": "3d animation style young traveler looking at golden sunrise over majestic mountains, hopeful mood"},
            {"hindi_text": "जो चीज़ आपके हिस्से की है, वो पूरी दुनिया की ताक़त मिलकर भी आपसे नहीं छीन सकती।", "image_prompt": "3d pixar animation style glowing golden key floating in magical warm light particles, cinematic"},
            {"hindi_text": "इसलिए दिल छोटा मत करो, तुम्हारी मेहनत और दुआ कभी बेकार नहीं जाएगी।", "image_prompt": "3d animation style joyful person standing on mountain peak looking at bright sky, inspiring"}
        ]
    }

try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf", 52)
except Exception:
    font = ImageFont.load_default()

clips = []
img_base_url = "".join(["https://", "image.", "pollinations", ".ai/prompt/"])

async def create_voice(text, filename):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="-4%")
    await communicate.save(filename)

for idx, scene in enumerate(data["scenes"]):
    v_file = f"voice_{idx}.mp3"
    i_file = f"scene_{idx}.jpg"
    asyncio.run(create_voice(scene["hindi_text"], v_file))
    
    audio = AudioFileClip(v_file)
    dur = audio.duration + 0.35
    
    prompt_encoded = urllib.parse.quote(scene["image_prompt"] + ", 3d pixar disney animation style, cinematic lighting, 8k, vertical, no text, no watermark")
    img_url = f"{img_base_url}{prompt_encoded}?width=1080&height=1920&nologo=true&seed={random.randint(1,99999)}"
    try:
        req = urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp, open(i_file, "wb") as out:
            out.write(resp.read())
        base_img = Image.open(i_file).convert("RGB").resize((1080, 1920))
    except Exception:
        base_img = Image.new("RGB", (1080, 1920), color=(18, 25, 45))

    # Cinematic dark caption box at bottom
    overlay = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rounded_rectangle([(45, 1310), (1035, 1730)], radius=30, fill=(0, 0, 0, 185))
    
    wrapped = "\n".join(textwrap.wrap(scene["hindi_text"], width=25))
    draw.multiline_text((540, 1520), wrapped, fill=(255, 235, 90), font=font, anchor="mm", align="center", spacing=15)
    
    final_frame = Image.alpha_composite(base_img.convert("RGBA"), overlay).convert("RGB")
    
    # Smooth Zoom-In Animation
    clip = ImageClip(np.array(final_frame)).set_duration(dur).set_audio(audio)
    clip = clip.resize(lambda t: 1 + 0.07 * (t / dur))
    clips.append(clip)

final_video = concatenate_videoclips(clips, method="compose")

# Soft Emotional Background Music (Royalty-Free)
bgm_url = "".join(["https://", "cdn.", "pixabay", ".com/download/audio/2022/05/27/audio_1808fbf07a.mp3"])
try:
    req = urllib.request.Request(bgm_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp, open("bgm.mp3", "wb") as out:
        out.write(resp.read())
    bgm = AudioFileClip("bgm.mp3").volumex(0.14)
    bgm = afx.audio_loop(bgm, duration=final_video.duration)
    final_audio = CompositeAudioClip([final_video.audio, bgm])
    final_video = final_video.set_audio(final_audio)
except Exception as e:
    print("BGM skipped:", e)

final_video.write_videofile("short.mp4", fps=24, codec="libx264", audio_codec="aac")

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
print("SUCCESS! Cinematic Animated Video Uploaded. Video ID:", res["id"])
