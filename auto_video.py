import os, sys, json, asyncio, urllib.parse, urllib.request, random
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

mode = sys.argv[1] if len(sys.argv) > 1 else "short"
is_long = (mode == "long")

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

part_num = 1
prev_context = "Ek nayi, sachhi lagne wali Jinnat aur purani haveli ki khaufnak aur emotional kahani shuru karo."
if not is_long:
    try:
        ch_res = youtube.channels().list(part="contentDetails", mine=True).execute()
        uploads_id = ch_res["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl_res = youtube.playlistItems().list(part="snippet", playlistId=uploads_id, maxResults=5).execute()
        for item in pl_res.get("items", []):
            t = item["snippet"]["title"]
            if "Part 1" in t:
                part_num = 2
                prev_context = f"Pichhla video '{t}' tha. Ab ussi Jinnat ki kahani ka Part 2 banao."
                break
            elif "Part 2" in t:
                part_num = 3
                prev_context = f"Pichhla video '{t}' tha. Ab ussi Jinnat ki kahani ka aakhiri Part 3 banao."
                break
    except Exception:
        pass

ending_line = "आगे जो हक़ीक़त सामने आई, उसने होश उड़ा दिए... पार्ट 2 के लिए इंतज़ार करें!" if part_num == 1 else (
    "असली राज़ अभी खुलना बाकी है... आखिरी पार्ट 3 के लिए इंतज़ार करें!" if part_num == 2 else
    "ऐसी ही सच्ची और रूह कंपा देने वाली कहानियों के लिए अभी सब्सक्राइब करें!"
)

if is_long:
    prompt = """
    Ek poori, emotional aur khaufnak Jinnat Horror Story likho jo bolne mein 3 se 3.5 minute chale (16 scenes, har scene 25-30 shabd).
    'hindi_text' SHUDDH DEVANAGARI HINDI mein likho.
    'image_prompt' English mein likho: "next-gen hyper-realistic dark horror 3D cinema, Unreal Engine 5.4, volumetric fog, ancient stone courtyard, lantern light, shadowy jinn, 8k, no text"
    Sirf valid JSON format mein jawab do:
    {"title": "रात के अंधेरे में जिन्नात की सच्ची दास्तान | Hindi Horror Story #jinnat", "description": "Full 3.5 Minute Jinnat Horror Story #horror #jinnat", "tags": ["hindi horror story", "jinnat ki kahani", "scary stories"], "scenes": [{"hindi_text": "...", "image_prompt": "..."}]}
    """
else:
    prompt = f"""
    Ek viral Jinnat Horror Story Shorts (35-45 seconds, 5 chhote scenes, har scene 10-12 shabd) likho.
    Episode: Part {part_num} of 3. Context: {prev_context}
    Aakhiri scene mein yeh line zaroor ho: "{ending_line}"
    'hindi_text' SHUDDH DEVANAGARI HINDI mein likho.
    'image_prompt' English mein likho: "next-gen hyper-realistic dark horror 3D cinema, Unreal Engine 5.4, volumetric fog, lantern light, shadowy jinn, 8k, no text"
    Sirf valid JSON format mein jawab do:
    {{"title": "Jinnat Ka Khaufnak Waqia (Part {part_num}) #shorts #jinnat", "description": "Jinnat Horror Story Part {part_num} #shorts #horror", "tags": ["shorts", "jinnat", "horror story"], "scenes": [{{"hindi_text": "...", "image_prompt": "..."}}]}}
    """

data = None
for model_id in ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-4-hydrogen"]:
    try:
        response = client.models.generate_content(model=model_id, contents=prompt)
        if response and response.text:
            raw_text = response.text.strip().removeprefix("```json").removesuffix("```").strip()
            data = json.loads(raw_text)
            break
    except Exception:
        continue

if not data:
    base_scenes = [
        {"hindi_text": "अमावस की अँधेरी रात, ज़ुबैर पुराने क़ब्रिस्तान के वीरान रास्ते से गुज़र रहा था।", "image_prompt": "next-gen dark horror Unreal Engine 5.4 young man walking with lantern near misty stone wall at night"},
        {"hindi_text": "अचानक हवा थम गई और पुराने बरगद के पीछे से दर्दनाक रोने की आवाज़ आई।", "image_prompt": "next-gen dark horror UE5.4 huge ancient tree in thick midnight fog, eerie moonlight"},
        {"hindi_text": "लालटेन की रोशनी में सामने एक लंबा काला साया खड़ा था जिसके पैर उल्टे थे।", "image_prompt": "terrifying tall dark shadowy jinn silhouette in fog, glowing eyes, Unreal Engine 5.4"},
        {"hindi_text": "ज़ुबैर ने काँपते होंठों से दुआ पढ़नी शुरू की, तो वह साया हवा में धुआँ बनने लगा।", "image_prompt": "golden light rays dispersing dark smoke shadow in midnight courtyard, UE5.4 cinematic"},
        {"hindi_text": ending_line, "image_prompt": "ancient stone archway in dark fog with glowing lantern on ground, horror UE5.4"}
    ]
    data = {
        "title": "पुरानी हवेली और जिन्नात का खौफनाक राज़ | Hindi Horror Story #jinnat" if is_long else f"पुरानी हवेली का खौफनाक साया (Part {part_num}) #shorts #jinnat",
        "description": "Scary Jinnat Horror Story in Hindi #jinnat #horror",
        "tags": ["jinnat", "horror story", "hindi horror"],
        "scenes": (base_scenes * 3) if is_long else base_scenes
    }

W, H = (1920, 1080) if is_long else (1080, 1920)
font_size = 64 if is_long else 76
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf", font_size)
except Exception:
    font = ImageFont.load_default()

vig_x = np.linspace(-1, 1, W)
vig_y = np.linspace(-1, 1, H)
xv, yv = np.meshgrid(vig_x, vig_y)
vignette_mask = np.clip(1.15 - 0.45 * np.sqrt(xv**2 + yv**2), 0.35, 1.0)[:, :, None]

clips = []
img_base_url = "".join(["https://", "image.", "pollinations", ".ai/prompt/"])

async def create_voice(text, filename):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="-6%", pitch="-8Hz")
    await communicate.save(filename)

for idx, scene in enumerate(data["scenes"]):
    v_file = f"voice_{idx}.mp3"
    i_file = f"scene_{idx}.jpg"
    asyncio.run(create_voice(scene["hindi_text"], v_file))
    
    audio = AudioFileClip(v_file)
    total_dur = audio.duration + 0.25
    
    style_suffix = ", next-gen hyper-realistic dark horror 3D cinema, Unreal Engine 5.4, volumetric fog, 8k, no text"
    prompt_encoded = urllib.parse.quote(scene["image_prompt"] + style_suffix)
    img_url = f"{img_base_url}{prompt_encoded}?width={W}&height={H}&model=flux&nologo=true&seed={random.randint(1,99999)}"
    try:
        req = urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp, open(i_file, "wb") as out:
            out.write(resp.read())
        arr = np.array(Image.open(i_file).convert("RGB").resize((W, H)), dtype=np.float32) * vignette_mask
        base_img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    except Exception:
        base_img = Image.new("RGB", (W, H), color=(10, 8, 18))

    if idx == 0 and is_long:
        base_img.save("thumb.jpg", quality=95)

    words = scene["hindi_text"].split()
    step = 4 if is_long else 2
    chunks = [" ".join(words[i:i+step]) for i in range(0, len(words), step)] or [scene["hindi_text"]]
    chunk_dur = total_dur / len(chunks)
    text_y = int(H * 0.85) if is_long else int(H * 0.56)

    scene_subclips = []
    for c_idx, chunk in enumerate(chunks):
        frame = base_img.copy()
        draw = ImageDraw.Draw(frame)
        text_color = (255, 70, 70) if (not is_long and idx == len(data["scenes"]) - 1) else (255, 240, 90)
        draw.text((W // 2, text_y), chunk, font=font, fill=text_color, anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
        c_clip = ImageClip(np.array(frame)).set_duration(chunk_dur)
        s1 = 1.0 + 0.11 * (c_idx / len(chunks))
        s2 = 1.0 + 0.11 * ((c_idx + 1) / len(chunks))
        c_clip = c_clip.resize(lambda t, a=s1, b=s2, d=chunk_dur: a + (b - a) * (t / d))
        scene_subclips.append(c_clip)

    scene_video = concatenate_videoclips(scene_subclips, method="compose").set_audio(audio)
    if idx > 0:
        scene_video = scene_video.crossfadein(0.25)
    clips.append(scene_video)

final_video = concatenate_videoclips(clips, method="compose", padding=-0.25)

bgm_url = "".join(["https://", "cdn.", "pixabay", ".com/download/audio/2022/10/25/audio_946b0939c8.mp3"])
try:
    req = urllib.request.Request(bgm_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp, open("bgm.mp3", "wb") as out:
        out.write(resp.read())
    bgm = afx.audio_loop(AudioFileClip("bgm.mp3").volumex(0.20), duration=final_video.duration)
    final_video = final_video.set_audio(CompositeAudioClip([final_video.audio, bgm]))
except Exception:
    pass

out_file = "output.mp4"
final_video.write_videofile(out_file, fps=24, codec="libx264", audio_codec="aac", preset="ultrafast", threads=4)

res = youtube.videos().insert(
    part="snippet,status",
    body={
        "snippet": {"title": data["title"][:95], "description": data["description"], "tags": data["tags"], "categoryId": "24"},
        "status": {"privacyStatus": "public"}
    },
    media_body=MediaFileUpload(out_file, chunksize=-1, resumable=True)
).execute()

if is_long and os.path.exists("thumb.jpg"):
    try:
        youtube.thumbnails().set(videoId=res["id"], media_body=MediaFileUpload("thumb.jpg")).execute()
    except Exception:
        pass

print(f"SUCCESS! Next-Gen ({mode.upper()}) Video Uploaded. Video ID:", res["id"])
