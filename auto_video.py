import os, sys, json, asyncio, urllib.parse, urllib.request, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.LANCZOS

from google import genai
import edge_tts
from moviepy.editor import VideoFileClip, ImageClip, AudioFileClip, concatenate_videoclips, CompositeAudioClip, afx, vfx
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

# Check previous Shorts for Part 1 -> Part 2 -> Part 3 series
part_num = 1
prev_context = "Ek nayi, sachhi lagne wali Jinnat aur purani haveli/qabristan ke raaste ki khaufnak aur emotional kahani shuru karo."
if not is_long:
    try:
        ch_res = youtube.channels().list(part="contentDetails", mine=True).execute()
        uploads_id = ch_res["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl_res = youtube.playlistItems().list(part="snippet", playlistId=uploads_id, maxResults=5).execute()
        for item in pl_res.get("items", []):
            t = item["snippet"]["title"]
            if "Part 1" in t:
                part_num = 2
                prev_context = f"Pichhla video '{t}' tha. Ab ussi Jinnat ki kahani ka Part 2 banao jahan raaz khulna shuru ho."
                break
            elif "Part 2" in t:
                part_num = 3
                prev_context = f"Pichhla video '{t}' tha. Ab ussi Jinnat ki kahani ka aakhiri Part 3 banao jisme khatarnak climax ho."
                break
            elif "Part 3" in t:
                part_num = 1
                break
    except Exception as e:
        print("History check skipped:", e)

ending_line = "आगे जो हक़ीक़त सामने आई, उसने होश उड़ा दिए... पार्ट 2 के लिए इंतज़ार करें!" if part_num == 1 else (
    "असली राज़ अभी खुलना बाकी है... आखिरी पार्ट 3 के लिए इंतज़ार करें!" if part_num == 2 else
    "ऐसी ही सच्ची और रूह कंपा देने वाली कहानियों के लिए अभी सब्सक्राइब करें!"
)

if is_long:
    prompt = """
    Ek poori, super emotional aur rूह कंपा देने वाली Jinnat Horror Story likho jo bolne mein lagbhag 3 se 3.5 minute (200 seconds) chale.
    Zaroori Niyam:
    1. Kahani mein 20 scenes hon (har scene mein 20-25 shabd ki gahri, darawani aur emotional Hindi/Urdu kahani ho).
    2. 'hindi_text' SHUDDH DEVANAGARI HINDI mein likho (jaise: जिन्नात, खौफनाक, वीरान, साया, चिराग़, दुआ, हक़ीक़त, रूह, अँधेरी रात).
    3. Har scene ke liye 'image_prompt' English mein likho: "next-gen hyper-realistic dark horror 3D cinema, Unreal Engine 5.4 Lumen lighting, volumetric moving fog, creepy ancient Mughal stone courtyard, flickering lantern, tall shadowy jinn moving in mist, IMAX 8k, no text"
    4. Sirf valid JSON format mein jawab do:
    {
      "title": "रात के अंधेरे में जिन्नात की सच्ची और खौफनाक दास्तान | Hindi Horror Story #jinnat #horror",
      "description": "Full 3.5 Minute Scary & Emotional Jinnat Horror Story in Hindi/Urdu #horrorstory #jinnat #bhoot #scary",
      "tags": ["hindi horror story", "jinnat ki kahani", "scary stories in hindi", "islamic horror", "real ghost story"],
      "scenes": [
        {"hindi_text": "सीन 1 की लाइन...", "image_prompt": "next-gen hyper-realistic dark horror UE5.4 scene 1"},
        ... (total 20 scenes)
      ]
    }
    """
else:
    prompt = f"""
    Ek viral, super emotional aur scary Jinnat Horror Story Shorts (strictly 35-45 seconds) likho.
    Current Episode: Part {part_num} of 3. Context: {prev_context}
    Zaroori Niyam:
    1. 'hindi_text' SHUDDH DEVANAGARI HINDI mein likho (jaise: जिन्नात, खौफनाक, वीरान, साया, चिराग़, दुआ, हक़ीक़त).
    2. Kahani mein 5 chhote scenes hon (har scene sirf 10-12 shabd ka ho), aur aakhiri scene mein yeh line zaroor ho: "{ending_line}"
    3. Har scene ke liye 'image_prompt' English mein likho: "next-gen hyper-realistic dark horror 3D cinema, Unreal Engine 5.4 Lumen lighting, volumetric moving fog, creepy ancient stone archway, flickering lantern, shadowy jinn silhouette, 8k, no text"
    4. Title mein "(Part {part_num})" aur "#shorts" zaroor likho.
    5. Sirf valid JSON format mein jawab do:
    {{
      "title": "Jinnat Ka Khaufnak Waqia (Part {part_num}) #shorts #jinnat #horror",
      "description": "Scary Jinnat Horror Story Part {part_num} #shorts #jinnat #horror #scary",
      "tags": ["shorts", "jinnat ki kahani", "horror story", "islamic horror", "scary stories"],
      "scenes": [
        {{"hindi_text": "सीन 1...", "image_prompt": "next-gen dark horror UE5.4 scene 1"}},
        {{"hindi_text": "सीन 2...", "image_prompt": "next-gen dark horror UE5.4 scene 2"}},
        {{"hindi_text": "सीन 3...", "image_prompt": "next-gen dark horror UE5.4 scene 3"}},
        {{"hindi_text": "सीन 4...", "image_prompt": "next-gen dark horror UE5.4 scene 4"}},
        {{"hindi_text": "{ending_line}", "image_prompt": "terrifying shadowy jinn moving in foggy stone archway, glowing eyes, UE5.4"}}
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
    base_scenes = [
        {"hindi_text": "अमावस की उस अँधेरी रात, ज़ुबैर पुराने क़ब्रिस्तान के पास वाले वीरान रास्ते से गुज़र रहा था।", "image_prompt": "next-gen dark horror Unreal Engine 5.4 young man walking with flickering lantern near misty ancient stone wall at night"},
        {"hindi_text": "अचानक हवा थम गई और पुराने बरगद के पेड़ के पीछे से किसी के रोने की दर्दनाक आवाज़ आई।", "image_prompt": "next-gen dark horror UE5.4 huge ancient banyan tree in thick moving midnight fog, eerie moonlight"},
        {"hindi_text": "लालटेन की रोशनी में सामने एक लंबा काला साया खड़ा था जिसके पैर उल्टे थे।", "image_prompt": "terrifying tall dark shadowy jinn silhouette moving in fog, glowing eyes, Unreal Engine 5.4 horror"},
        {"hindi_text": "ज़ुबैर ने काँपते होंठों से दुआ पढ़नी शुरू की, तो वह साया हवा में धुआँ बनने लगा।", "image_prompt": "magical golden light rays dispersing dark smoke shadow in midnight courtyard, UE5.4 cinematic"},
        {"hindi_text": ending_line, "image_prompt": "ancient stone archway in dark fog with glowing lantern on ground, suspenseful horror UE5.4"}
    ]
    data = {
        "title": "पुरानी हवेली और जिन्नात का खौफनाक राज़ | Hindi Horror Story #jinnat" if is_long else f"पुरानी हवेली का खौफनाक साया (Part {part_num}) #shorts #jinnat",
        "description": "Scary Jinnat Horror Story in Hindi #jinnat #horror",
        "tags": ["jinnat", "horror story", "hindi horror", "scary stories"],
        "scenes": (base_scenes * 4) if is_long else base_scenes
    }

W, H = (1920, 1080) if is_long else (1080, 1920)
font_size = 64 if is_long else 76
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf", font_size)
except Exception:
    font = ImageFont.load_default()

# Pre-create cinematic vignette overlay for modern editing look
vig_x = np.linspace(-1, 1, W)
vig_y = np.linspace(-1, 1, H)
xv, yv = np.meshgrid(vig_x, vig_y)
radius = np.sqrt(xv**2 + yv**2)
vignette_mask = np.clip(1.15 - 0.45 * radius, 0.35, 1.0)[:, :, None]

def apply_cinematic_grade(pil_img):
    arr = np.array(pil_img, dtype=np.float32) * vignette_mask
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

clips = []
img_base_url = "".join(["https://", "image.", "pollinations", ".ai/prompt/"])
vid_base_url = "".join(["https://", "video.", "pollinations", ".ai/prompt/"])

async def create_voice(text, filename):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="-6%", pitch="-8Hz")
    await communicate.save(filename)

for idx, scene in enumerate(data["scenes"]):
    v_file = f"voice_{idx}.mp3"
    i_file = f"scene_{idx}.jpg"
    m_file = f"motion_{idx}.mp4"
    asyncio.run(create_voice(scene["hindi_text"], v_file))
    
    audio = AudioFileClip(v_file)
    total_dur = audio.duration + 0.25
    
    style_suffix = ", next-gen hyper-realistic dark horror 3D cinema, Unreal Engine 5.4 Lumen lighting, volumetric moving fog, IMAX 8k, no text, no old cartoon"
    prompt_encoded = urllib.parse.quote(scene["image_prompt"] + style_suffix)
    seed = random.randint(1, 99999)
    
    # 1. Try New-Gen AI Motion Video Clip first
    has_motion_video = False
    vid_url = f"{vid_base_url}{prompt_encoded}?width={W}&height={H}&seed={seed}"
    try:
        req = urllib.request.Request(vid_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=45) as resp, open(m_file, "wb") as out:
            if resp.status == 200:
                out.write(resp.read())
                if os.path.getsize(m_file) > 50000:
                    has_motion_video = True
    except Exception:
        has_motion_video = False

    # 2. Download Ultra-HD Next-Gen Render as fallback / thumbnail
    img_url = f"{img_base_url}{prompt_encoded}?width={W}&height={H}&model=flux&nologo=true&seed={seed}"
    try:
        req = urllib.request.Request(img_url, headers={"User-Agent": "Mozilla/5.0"})
