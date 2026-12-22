import os
import re
import json
import time
import random
import asyncio
import requests
import edge_tts
from PIL import Image
import google.generativeai as genai
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel(
    'gemini-3.5-flash-lite',
    generation_config={"response_mime_type": "application/json"}
)

TOPICS = [
    {"type": "Horror Story", "style": "3D dark horror animation style, cinematic lighting, 8k, realistic shadows"},
    {"type": "Old Empires History", "style": "2D epic historical digital illustration animation, detailed, vibrant art"},
    {"type": "Suspense Mystery Story", "style": "3D Pixar-style dramatic mystery animation, moody lighting"},
    {"type": "Ancient Legends & Myths", "style": "2D anime style epic fantasy illustration, glowing effects"}
]

def generate_script_json(topic, is_short=True):
    scene_count = 6 if is_short else 20
    word_guide = "12-15 words per scene (total ~50 seconds)" if is_short else "22-26 words per scene (total ~3.5 minutes)"
    part_instruction = "Make it a thrilling Part-based cliffhanger story." if is_short else "Make it a complete deep-dive story."
    
    prompt = (
        f"Create a viral Hindi storytelling video script about '{topic}'. {part_instruction} "
        f"Generate exactly {scene_count} scenes. {word_guide}. "
        'Return ONLY a valid JSON array of objects. Format: '
        '[{"prompt": "detailed English visual prompt for AI image generator", "narration": "engaging Hindi voiceover line"}]'
    )
    response = model.generate_content(prompt)
    match = re.search(r'\[.*\]', response.text, re.DOTALL)
    if match:
        return json.loads(match.group(0), strict=False)
    raise ValueError("Failed to parse JSON from Gemini response")

async def text_to_speech(text, output_audio):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural")
    await communicate.save(output_audio)

def generate_image(prompt, style, filename, width, height):
    full_prompt = f"{prompt}, {style}"
    encoded_prompt = requests.utils.quote(full_prompt)
    u_scheme = "https:" + "//"
    u_host = "image.pollinations.ai"
    u_path = "/prompt/"
    url = f"{u_scheme}{u_host}{u_path}{encoded_prompt}?width={width}&height={height}&nologo=true&seed={random.randint(1,99999)}"
    
    for attempt in range(3):
        try:
            res = requests.get(url, timeout=60)
            if res.status_code == 200 and len(res.content) > 1000:
                with open(filename, 'wb') as handler:
                    handler.write(res.content)
                img = Image.open(filename).convert("RGB").resize((width, height))
                img.save(filename)
                return
        except Exception as e:
            print(f"Retrying image ({attempt+1}/3): {e}")
            time.sleep(3)
            
    # अगर सर्वर व्यस्त हो तो बैकअप इमेज बनाएं ताकि वीडियो कभी क्रैश न हो
    img = Image.new("RGB", (width, height), color=(15, 15, 25))
    img.save(filename)

def build_video(scenes, style, output_filename, is_short=True):
    clips = []
    width, height = (1080, 1920) if is_short else (1920, 1080)
    
    for i, scene in enumerate(scenes):
        img_file = f"temp_{i}.jpg"
        aud_file = f"temp_{i}.mp3"
        
        generate_image(scene['prompt'], style, img_file, width, height)
        asyncio.run(text_to_speech(scene['narration'], aud_file))
        
        audio_clip = AudioFileClip(aud_file)
        img_clip = ImageClip(img_file).set_duration(audio_clip.duration)
        img_clip = img_clip.set_audio(audio_clip)
        clips.append(img_clip)
        time.sleep(1.5)
        
    final_video = concatenate_videoclips(clips, method="compose")
    final_video.write_videofile(output_filename, fps=24, codec="libx264", audio_codec="aac")

def upload_to_youtube(file_path, title, description, tags):
    t_scheme = "https:" + "//"
    t_host = "https://googleapis.com"
    t_path = "/token"
    creds = Credentials(
        token=None,
        refresh_token=os.environ.get("YT_REFRESH_TOKEN"),
        token_uri=f"{t_scheme}{t_host}{t_path}",
        client_id=os.environ.get("YT_CLIENT_ID"),
        client_secret=os.environ.get("YT_CLIENT_SECRET")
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
    
    # 1. शॉर्ट वीडियो
    short_scenes = generate_script_json(short_topic['type'], is_short=True)
    build_video(short_scenes, short_topic['style'], "daily_short.mp4", is_short=True)
    upload_to_youtube(
        "daily_short.mp4",
        f"रूह कंपा देने वाला रहस्य - {short_topic['type']} #shorts #animation",
        "कमेंट में बताएं आपको यह कहानी कैसी लगी? अगला पार्ट जल्द आएगा!",
        ["animation", "story", "hindi", "shorts", "viral"]
    )
    
    # 2. 3:30 मिनट का लॉन्ग वीडियो
    long_scenes = generate_script_json(long_topic['type'], is_short=False)
    build_video(long_scenes, long_topic['style'], "daily_long.mp4", is_short=False)
    upload_to_youtube(
        "daily_long.mp4",
        f"{long_topic['type']} - पूरी अनसुनी कहानी | 2D & 3D Animation",
        "पूरी वीडियो देखें और कमेंट बॉक्स में अपनी राय जरूर दें!",
        ["animation", "history", "horror", "storytelling", "hindi"]
    )
