import os, json, asyncio, urllib.parse, urllib.request, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.LANCZOS

from google import genai
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips, CompositeAudioClip, afx
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"].strip())
yt_token = os.environ["YT_REFRESH_TOKEN"].strip()
creds_info = json.loads(os.environ["YT_CLIENT_JSON"])
client_data = creds_info.get("web") or creds_info.get("installed")

creds = Credentials(
    token=None,
    refresh_token=yt_token,
    token_uri="".join(["https://", "oauth2.", "googleapis", ".com/token"]),
    client_id=client_data["client_id"],
    client_secret=client_data["client_secret"]
)
youtube = build("youtube", "v3", credentials=creds)

# Check previous video to continue Part 1 -> Part 2 -> Part 3 automatically
last_title = ""
try:
    ch_res = youtube.channels().list(part="contentDetails", mine=True).execute()
    uploads_id = ch_res["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    pl_res = youtube.playlistItems().list(part="snippet", playlistId=uploads_id, maxResults=1).execute()
    if pl_res.get("items"):
        last_title = pl_res["items"][0]["snippet"]["title"]
except Exception as e:
    print("History check skipped:", e)

part_num = 1
prev_context = "Ek nayi, sachhi lagne wali Jinnat aur purani haveli/qabristan ke raaste ki khaufnak aur emotional kahani shuru karo."
if "Part 1" in last_title:
    part_num = 2
    prev_context = f"Pichhla video '{last_title}' tha. Ab ussi Jinnat ki kahani ka Part 2 banao jahan raaz khulna shuru ho aur dar aur badh jaye."
elif "Part 2" in last_title:
    part_num = 3
    prev_context = f"Pichhla video '{last_title}' tha. Ab ussi Jinnat ki kahani ka aakhiri Part 3 banao jisme emotional twist aur dua/iman ki taqat se climax ho."

ending_line = "आगे जो हक़ीक़त सामने आई, उसने होश उड़ा दिए... पार्ट 2 के लिए इंतज़ार करें!" if part_num == 1 else (
    "असली राज़ अभी खुलना बाकी है... आखिरी पार्ट 3 के लिए इंतज़ार करें!" if part_num == 2 else
    "ऐसी ही सच्ची और रूह कंपा देने वाली कहानियों के लिए अभी सब्सक्राइब करें!"
)

prompt = f"""
Ek viral, super emotional aur scary Jinnat Horror Story Shorts (35-45 seconds) likho jo Muslim audience aur Hindi/Urdu viewers ke dil ko chhoo le.
Current Episode: Part {part_num} of 3.
Context: {prev_context}

Zaroori Niyam:
1. 'hindi_text' SHUDDH DEVANAGARI HINDI mein likho, lekin usmein dil ko chhoone wale Urdu-Hindi lafz shamil karo (jaise: जिन्नात, खौफनाक, वीरान, साया, चिराग़, दुआ, हक़ीक़त, रूह, अँधेरी रात) taaki voiceover bilkul sachhe qissago jaisa lage.
2. Kahani mein 6 chhote scenes hon, aur aakhiri scene mein yeh line zaroor ho: "{ending_line}"
3. Har scene ke liye 'image_prompt' English mein likho: "dark cinematic 3d animation, mysterious shadowy jinn figure in foggy ancient stone courtyard, glowing lantern light, crescent moon, moody emotional horror atmosphere, unreal engine 5, 8k, no text"
4. Title mein "(Part {part_num})" zaroor likho.
5. Sirf valid JSON format mein jawab do:
{{
  "title": "Jinnat Ka Khaufnak Waqia (Part {part_num}) #shorts #jinnat #horror",
  "description": "True style Jinnat Horror & Emotional Story Part {part_num} #shorts #jinnat #horror #urdu #hindi #scary",
  "tags": ["shorts", "jinnat ki kahani", "horror story", "islamic horror", "sachha waqia", "scary stories"],
  "scenes": [
    {{"hindi_text": "सीन 1 की छोटी खौफनाक लाइन...", "image_prompt": "dark cinematic 3d scene 1 in English"}},
    {{"hindi_text": "सीन 2 की छोटी खौफनाक लाइन...", "image_prompt": "dark cinematic 3d scene 2 in English"}},
    {{"hindi_text": "सीन 3 की छोटी खौफनाक लाइन...", "image_prompt": "dark cinematic 3d scene 3 in English"}},
    {{"hindi_text": "सीन 4 की छोटी खौफनाक लाइन...", "image_prompt": "dark cinematic 3d scene 4 in English"}},
    {{"hindi_text": "सीन 5 की छोटी खौफनाक लाइन...", "image_prompt": "dark cinematic 3d scene 5 in English"}},
    {{"hindi_text": "{ending_line}", "image_prompt": "mysterious tall shadow jinn standing near ancient stone arch in fog, glowing golden eyes, cinematic horror"}}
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
        "title": f"पुरानी मस्जिद के पीछे वाला वीरान रास्ता (Part {part_num}) #shorts #jinnat",
        "description": "Khaufnak aur Emotional Jinnat Story #shorts #jinnat #horror",
        "tags": ["shorts", "jinnat", "horror story", "hindi", "urdu"],
        "scenes": [
            {"hindi_text": "अमावस की उस अँधेरी रात, ज़ुबैर पुराने क़ब्रिस्तान के पास वाले वीरान रास्ते से गुज़र रहा था।", "image_prompt": "dark cinematic 3d animation young man walking with glowing lantern near misty ancient stone wall at night, crescent moon"},
            {"hindi_text": "अचानक हवा थम गई और एक पुराने पेड़ के पीछे से किसी के रोने की दर्दनाक आवाज़ आई।", "image_prompt": "dark horror 3d huge ancient banyan tree in thick midnight fog, eerie blue moonlight, mysterious atmosphere"},
            {"hindi_text": "ज़ुबैर ने जैसे ही लालटेन ऊपर उठाई, सामने एक लंबा काला साया खड़ा था जिसके पैर उल्टे थे।", "image_prompt": "terrifying tall dark shadowy jinn silhouette standing in fog, glowing eyes, dark cinematic 3d style"},
            {"hindi_text": "उस साये की आँखों में खौफ नहीं, बल्कि सदियों पुराना एक गहरा दर्द और बेबसी थी।", "image_prompt": "close up mysterious shadowy figure with glowing amber eyes in dark mist, emotional cinematic lighting"},
            {"hindi_text": "ज़ुबैर ने काँपते होंठों से दुआ पढ़नी शुरू की, तो वह साया धीरे-धीरे हवा में धुआँ बनने लगा।", "image_prompt": "magical golden light rays dispersing dark smoke shadow in midnight courtyard, cinematic 3d animation"},
            {"hindi_text": ending_line, "image_prompt": "ancient stone archway in dark fog with glowing lantern on ground, suspenseful horror 3d"}
        ]
    }

try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf", 72)
except Exception:
    font = ImageFont.load_default()

clips = []
img_base_url = "".join(["https://", "image.", "pollinations", ".ai/prompt/"])

async def create_voice(text, filename):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="-7%", pitch="-5Hz")
    await communicate.save(filename)

for idx, scene in enumerate(data["scenes"]):
    v_file = f"voice_{idx}.mp3"
    i_file = f"scene_{idx}.jpg"
    asyncio.run(create_voice(scene["hindi_text"], v_file))
    
    audio = AudioFileClip(v_file)
    total_dur = audio.duration + 0.15
    
    prompt_encoded = urllib.parse.quote(scene["image_prompt"] + ", dark cinematic horror 3d animation, atmospheric fog, unreal engine 5, 8k, vertical 9:16, no text")
    img_url = f"{img_base_url}{prompt_encoded}?width=1080&height=1920&nologo=true&seed={random.randint(1,99999)}"
    try:
        req = urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp, open(i_file, "wb") as out:
            out.write(resp.read())
        base_img = Image.open(i_file).convert("RGB").resize((1080, 1920))
    except Exception:
        base_img = Image.new("RGB", (1080, 1920), color=(10, 8, 18))

    words = scene["hindi_text"].split()
    chunks = [" ".join(words[i:i+2]) for i in range(0, len(words), 2)] or [scene["hindi_text"]]
    chunk_dur = total_dur / len(chunks)
    
    scene_subclips = []
    for c_idx, chunk in enumerate(chunks):
        frame = base_img.copy()
        draw = ImageDraw.Draw(frame)
        text_color = (255, 75, 75) if idx == len(data["scenes"]) - 1 else (255, 235, 85)
        draw.text(
            (540, 1080),
            chunk,
            font=font,
            fill=text_color,
            anchor="mm",
            stroke_width=8,
            stroke_fill=(0, 0, 0)
        )
        c_clip = ImageClip(np.array(frame)).set_duration(chunk_dur)
        start_scale = 1.0 + 0.10 * (c_idx / len(chunks))
        end_scale = 1.0 + 0.10 * ((c_idx + 1) / len(chunks))
        c_clip = c_clip.resize(lambda t, s1=start_scale, s2=end_scale, d=chunk_dur: s1 + (s2 - s1) * (t / d))
        scene_subclips.append(c_clip)
        
    scene_video = concatenate_videoclips(scene_subclips, method="compose").set_audio(audio)
    clips.append(scene_video)

final_video = concatenate_videoclips(clips, method="compose")

# Emotional + Scary Dark Background Music
bgm_url = "".join(["https://", "cdn.", "pixabay", ".com/download/audio/2022/10/25/audio_946b0939c8.mp3"])
try:
    req = urllib.request.Request(bgm_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp, open("bgm.mp3", "wb") as out:
        out.write(resp.read())
    bgm = AudioFileClip("bgm.mp3").volumex(0.20)
    bgm = afx.audio_loop(bgm, duration=final_video.duration)
    final_audio = CompositeAudioClip([final_video.audio, bgm])
    final_video = final_video.set_audio(final_audio)
except Exception as e:
    print("BGM skipped:", e)

final_video.write_videofile("short.mp4", fps=24, codec="libx264", audio_codec="aac")

request_body = {
    "snippet": {
        "title": data["title"][:95],
        "description": data["description"],
        "tags": data["tags"],
        "categoryId": "24"
    },
    "status": {"privacyStatus": "public"}
}

media = MediaFileUpload("short.mp4", chunksize=-1, resumable=True)
