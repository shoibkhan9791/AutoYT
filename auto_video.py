import os
import random
import asyncio
import requests
import edge_tts
import google.generativeai as genai
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# 1. API सेटअप (GitHub Secrets से आएगा)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-flash')

# टॉपिक्स और स्टाइल की लिस्ट (रोज़ बदलेगी)
TOPICS = [
    {"type": "Horror Story", "style": "3D dark horror animation style, cinematic lighting, 8k"},
    {"type": "Old Empires History", "style": "2D epic historical digital illustration animation, detailed, vibrant"},
    {"type": "Mystery & Suspense (Part 1)", "style": "3D Pixar-like mystery animation, dramatic shadows"},
    {"type": "Mythological Legends", "style": "2D anime style epic fantasy art, glowing effects"}
]

def generate_script(video_type, duration_desc):
    prompt = f"""
    Write a viral, engaging Hindi storytelling script about '{video_type}'.
    Length: {duration_desc}.
    Rules:
    - Start with a shocking hook in the first 3 seconds so viewers don't skip.
    - Break the story into 5 clear scenes.
    - For each scene, provide:
      SCENE_PROMPT: (English description for AI image generator)
      NARRATION: (Hindi voiceover text)
    """
    response = model.generate_content(prompt)
    return response.text

async def text_to_speech(text, output_audio):
    # दमदार हिंदी आवाज़ (Madhur या Swara)
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural")
    await communicate.save(output_audio)

def generate_image(prompt, style, filename):
    full_prompt = f"{prompt}, {style}"
    # Pollinations AI (100% Free, No API Key required)
    url = f"https://pollinations.ai{requests.utils.quote(full_prompt)}?width=1080&height=1920&nologo=true"
    img_data = requests.get(url).content
    with open(filename, 'wb') as handler:
        handler.write(img_data)

def create_video(scenes, output_filename, is_short=True):
    clips = []
    for i, scene in enumerate(scenes):
        img_file = f"scene_{i}.jpg"
        aud_file = f"scene_{i}.mp3"
        
        generate_image(scene['prompt'], scene['style'], img_file)
        asyncio.run(text_to_speech(scene['narration'], aud_file))
        
        audio_clip = AudioFileClip(aud_file)
        # इमेज को ऑडियो की लंबाई के बराबर रखें और हल्का ज़ूम (Animation) दें
        img_clip = ImageClip(img_file).set_duration(audio_clip.duration)
        img_clip = img_clip.resize(lambda t: 1 + 0.04 * t) # Smooth Zoom-in effect
        img_clip = img_clip.set_audio(audio_clip)
        clips.append(img_clip)
        
    final_video = concatenate_videoclips(clips, method="compose")
    final_video.write_videofile(output_filename, fps=24, codec="libx264", audio_codec="aac")

def upload_to_youtube(file_path, title, description, tags):
    creds = Credentials(
        token=None,
        refresh_token=os.environ.get("YT_REFRESH_TOKEN"),
        token_uri="https://googleapis.com",
        client_id=os.environ.get("YT_CLIENT_ID"),
        client_secret=os.environ.get("YT_CLIENT_SECRET")
    )
    youtube = build("youtube", "v3", credentials=creds)
    
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": "24" # Entertainment
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False # इससे कमेंट बॉक्स हमेशा OPEN रहेगा
        }
    }
    
    media = MediaFileUpload(file_path, chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    print("Uploaded Video ID:", response["id"])

if __name__ == "__main__":
    # 1. शॉर्ट वीडियो के लिए अलग टॉपिक
    short_topic = random.choice(TOPICS)
    print(f"Generating Short on: {short_topic['type']}")
    # (यहाँ स्क्रिप्ट पार्सिंग का लॉजिक लगेगा - उदाहरण के लिए डमी डेटा)
    sample_scenes = [
        {"prompt": "A haunted ancient fort in India at midnight, foggy", "style": short_topic['style'], "narration": "राजस्थान के इस किले में रात 12 बजे के बाद जो होता है, उसे देखकर आपकी रूह कांप जाएगी।"},
        {"prompt": "Ghostly shadow standing near an old royal throne", "style": short_topic['style'], "narration": "कहा जाता है कि आज भी यहाँ पुराने राजा की आत्मा भटकती है। पूरी कहानी अगले पार्ट में!"}
    ]
    create_video(sample_scenes, "daily_short.mp4", is_short=True)
    upload_to_youtube(
        "daily_short.mp4", 
        f"रूह कंपा देने वाली कहानी - Part 1 #shorts #{short_topic['type'].replace(' ', '')}", 
        "कमेंट में बताएं क्या आप यहाँ जाना चाहेंगे? अगला पार्ट जल्द आएगा!", 
        ["horror", "animation", "story", "shorts"]
    )
