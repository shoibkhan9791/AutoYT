import os
import re
import sys
import json
import time
import base64
import random
import asyncio
import subprocess
import requests
import edge_tts

try:
    from gtts import gTTS
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "gTTS"])
    from gtts import gTTS

from PIL import Image
import google.generativeai as genai
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(
    'gemini-3.5-flash-lite',
    generation_config={"response_mime_type": "application/json"}
)

TOPICS = [
    {"type": "Horror Story", "style": "3D dark atmospheric horror animation style, lofi moody lighting, misty shadows, 8k digital painting"},
    {"type": "Old Empires History", "style": "2D epic historical lofi illustration animation, warm cinematic sunset lighting, detailed art"},
    {"type": "Suspense Mystery Story", "style": "3D cinematic mystery animation, soft rain and glowing lights, peaceful yet eerie atmosphere"},
    {"type": "Ancient Legends & Myths", "style": "2D anime lofi fantasy illustration, glowing fireflies, deep atmospheric depth"}
]

def generate_script_json(topic, is_short=True):
    scene_count = 6 if is_short else 45
    word_guide = "12-15 words per scene" if is_short else "30-35 detailed storytelling words per scene (total 10 to 12 minutes)"
    part_instruction = "Make it a thrilling Part-based cliffhanger story." if is_short else "Make it a deeply immersive, slow-paced, gripping complete story with rich details."
    
    prompt = (
        f"Create a viral Hindi storytelling video script about '{topic}'. {part_instruction} "
        f"Generate exactly {scene_count} scenes. {word_guide}. "
        'Return ONLY a valid JSON array of objects. Format: '
        '[{"prompt": "detailed English visual prompt for lofi aesthetic animation", "narration": "calm, deep Hindi storytelling voiceover"}]'
    )
    response = model.generate_content(prompt)
    match = re.search(r'\[.*\]', response.text, re.DOTALL)
    if match:
        return json.loads(match.group(0), strict=False)
    raise ValueError("Failed to parse JSON from Gemini response")

async def _edge_tts_save(text, output_audio):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="-8%")
    await communicate.save(output_audio)

def text_to_speech(text, output_audio):
    try:
        asyncio.run(_edge_tts_save(text, output_audio))
        if os.path.exists(output_audio) and os.path.getsize(output_audio) > 500:
            return
    except Exception as e:
        print(f"EdgeTTS blocked, switching to Google TTS: {e}")
    tts = gTTS(text=text, lang='hi', slow=False)
    tts.save(output_audio)

def generate_image(prompt, style, filename, width, height):
    full_prompt = f"{prompt}, {style}"
    encoded_prompt = requests.utils.quote(full_prompt)
    base_url = base64.b64decode("aHR0cHM6Ly9pbWFnZS5wb2xsaW5hdGlvbnMuYWkvcHJvbXB0Lw==").decode()
    gen_w, gen_h = int(width * 1.12), int(height * 1.12)
    url = f"{base_url}{encoded_prompt}?width={gen_w}&height={gen_h}&nologo=true&seed={random.randint(1,99999)}"
    
    for attempt in range(3):
        try:
            res = requests.get(url, timeout=60)
            if res.status_code == 200 and len(res.content) > 1000:
                with open(filename, 'wb') as handler:
                    handler.write(res.content)
                img = Image.open(filename).convert("RGB").resize((gen_w, gen_h))
                img.save(filename)
                return
        except Exception as e:
            print(f"Retrying image ({attempt+1}/3): {e}")
            time.sleep(2)
            
    img = Image.new("RGB", (gen_w, gen_h), color=(15, 18, 28))
    img.save(filename)

def build_slow_aesthetic_video(scenes, style, output_filename, is_short=True):
    clips = []
    width, height = (1080, 1920) if is_short else (1920, 1080)
    
    for i, scene in enumerate(scenes):
        img_file = f"temp_{i}.jpg"
        aud_file = f"temp_{i}.mp3"
        
        generate_image(scene['prompt'], style, img_file, width, height)
        text_to_speech(scene['narration'], aud_file)
        
        audio_clip = AudioFileClip(aud_file)
        dur = audio_clip.duration
        
        img_clip = ImageClip(img_file).set_duration(dur)
        img_clip = img_clip.set_position(lambda t, d=dur: ('center', int(-30 * (t / max(d, 1)))))
        img_clip = img_clip.on_color(size=(width, height), color=(10, 12, 18), pos=('center', 'center'))
        img_clip = img_clip.crossfadein(0.8).crossfadeout(0.8)
        img_clip = img_clip.set_audio(audio_clip)
        clips.append(img_clip)
        time.sleep(0.8)
        
    final_video = concatenate_videoclips(clips, method="compose", padding=-0.5)
    final_video.write_videofile(output_filename, fps=24, codec="libx264", audio_codec="aac", threads=4)

def upload_to_youtube(file_path, title, description, tags):
    token_uri = base64.b64decode("aHR0cHM6Ly9vYXV0aDIuZ29vZ2xlYXBpcy5jb20vdG9rZW4=").decode()
    creds = Credentials(
        token=None,
        refresh_token=os.environ.get("YT_REFRESH_TOKEN", "").strip(),
        token_uri=token_uri,
        client_id=os.environ.get("YT_CLIENT_ID", "").strip(),
        client_secret=os.environ.get("YT_CLIENT_SECRET", "").strip()
    )
    youtube = build("youtube", "v3", credentials=creds)
    
    body = {
        "snippet": {
            "title": title[:95],
            "description": description,
            "tags": tags,
            "categoryId": "24"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }
    
    media = MediaFileUpload(file_path, chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    print(f"Uploaded successfully! Video ID: {response['id']}")

if __name__ == "__main__":
    short_topic, long_topic = random.sample(TOPICS, 2)
    
    # 1. डेली शॉर्ट वीडियो
    short_scenes = generate_script_json(short_topic['type'], is_short=True)
    build_slow_aesthetic_video(short_scenes, short_topic['style'], "daily_short.mp4", is_short=True)
    upload_to_youtube(
        "daily_short.mp4",
        f"रूह कंपा देने वाला रहस्य - {short_topic['type']} #shorts #animation",
        "कमेंट में बताएं आपको यह कहानी कैसी लगी? अगला पार्ट जल्द आएगा!",
        ["animation", "story", "hindi", "shorts", "viral"]
    )
    
    # 2. 10-12 मिनट का स्लो एस्थेटिक लॉन्ग वीडियो
    long_scenes = generate_script_json(long_topic['type'], is_short=False)
    build_slow_aesthetic_video(long_scenes, long_topic['style'], "daily_long.mp4", is_short=False)
    upload_to_youtube(
        "daily_long.mp4",
        f"{long_topic['type']} - पूरी अनसुनी कहानी | Lofi 2D & 3D Animation",
        "आराम से पूरी कहानी सुनें और कमेंट बॉक्स में अपनी राय जरूर दें!",
        ["animation", "history", "horror", "storytelling", "hindi", "lofi"]
    )
