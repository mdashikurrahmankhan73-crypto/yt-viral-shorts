import os
import json
import random
import asyncio
import subprocess
import textwrap
import requests
import feedparser
import edge_tts
from google import genai
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
PIXABAY_API_KEY = os.environ["PIXABAY_API_KEY"]
YT_TOKEN_JSON = os.environ["YT_TOKEN_JSON"]

CHANNEL_WATERMARK = "@djashbangladesh7983"

VISUAL_KEYWORDS = [
    "misty forest", "ocean waves", "night sky stars", "mountain sunrise",
    "rain on window", "calm lake", "waterfall nature", "clouds",
    "space", "city night", "northern lights", "sunset beach"
]

def get_realtime_trends():
    try:
        feed = feedparser.parse("https://google.com")
        trends = [entry.title for entry in feed.entries[:10]]
        if trends:
            return ", ".join(trends)
    except Exception as e:
        print("Trend fetch skipped:", e)
    return "Human Psychology, Self Improvement, Money Mindset, Secret Habits"

def generate_viral_script():
    client = genai.Client(api_key=GEMINI_API_KEY)
    current_trends = get_realtime_trends()
    
    prompt = f"""
    You are a viral YouTube Shorts strategist. 
    Current real-time trending topics: [{current_trends}].
    
    Task: Create a deeply relatable, curiosity-inducing fact about human psychology, success, or mindset (optionally inspired by trends) that stops people from scrolling.
    
    Rules:
    1. Start with a powerful 3-word psychological HOOK.
    2. Total length must be strictly 17 to 22 words (7 to 9 seconds spoken).
    3. Simple, engaging English. No emojis in the script.
    4. Return ONLY valid JSON in this exact format:
    {{
      "script": "The viral spoken text here",
      "title": "Catchy YouTube Shorts Title under 60 chars #Shorts",
      "description": "Engaging description asking a question to boost comments + #Shorts #Psychology #Mindset #Facts"
    }}
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    text = response.text.strip()
    if text.startswith("```json"):
        text = text[7:-3].strip()
    elif text.startswith("```"):
        text = text[3:-3].strip()
    return json.loads(text)

async def generate_voice(text, output_audio="voice.mp3"):
    voices = ["en-US-ChristopherNeural", "en-US-AriaNeural", "en-GB-RyanNeural"]
    chosen_voice = random.choice(voices)
    communicate = edge_tts.Communicate(text, chosen_voice, rate="+5%")
    await communicate.save(output_audio)

def download_pixabay_video(output_video="bg.mp4"):
    keyword = random.choice(VISUAL_KEYWORDS).replace(" ", "+")
    base_url = "https://pixabay.com" + "/api/videos/"
    url = f"{base_url}?key={PIXABAY_API_KEY}&q={keyword}&orientation=vertical&per_page=20"
    res = requests.get(url).json()
    hits = res.get("hits", [])
    
    if not hits:
        res = requests.get(f"{base_url}?key={PIXABAY_API_KEY}&q=nature&orientation=vertical&per_page=20").json()
        hits = res.get("hits", [])
        
    chosen = random.choice(hits)
    videos = chosen["videos"]
    mp4_url = videos.get("medium", {}).get("url") or videos.get("small", {}).get("url")
    
    video_data = requests.get(mp4_url).content
    with open(output_video, "wb") as f:
        f.write(video_data)

def create_final_short(script_text, bg_video="bg.mp4", voice_audio="voice.mp3", output_short="final_short.mp4"):
    wrapped_text = "\n".join(textwrap.wrap(script_text, width=22))
    with open("caption_text.txt", "w", encoding="utf-8") as f:
        f.write(wrapped_text)

    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", voice_audio
    ])
    audio_duration = float(probe.strip())
    final_duration = max(7.5, audio_duration + 0.8)

    vf_filter = (
        "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        "eq=brightness=-0.15:contrast=1.08,"
        "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
        "textfile=caption_text.txt:fontcolor=white:fontsize=54:"
        "box=1:boxcolor=black@0.58:boxborderw=22:"
        "x=(w-text_w)/2:y=(h-text_h)/2:line_spacing=16,"
        f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
        f"text='{CHANNEL_WATERMARK}':fontcolor=white@0.65:fontsize=32:"
        f"x=(w-text_w)/2:y=h-220"
    )

    cmd = [
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", bg_video,
        "-i", voice_audio,
        "-vf", vf_filter,
        "-t", str(final_duration),
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        output_short
    ]
    subprocess.run(cmd, check=True)

def upload_to_youtube(video_path, title, description):
    scope_url = "https://www." + "googleapis.com" + "/auth/youtube.upload"
    token_info = json.loads(YT_TOKEN_JSON)
    creds = Credentials.from_authorized_user_info(token_info, [scope_url])
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())

    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": title[:95],
            "description": description,
            "tags": ["Shorts", "Psychology", "Facts", "Mindset"],
            "categoryId": "22"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    print("YouTube Short Published! Video ID:", response.get("id"))

async def main():
    print("1. Generating Viral Script...")
    data = generate_viral_script()
    print("Title:", data["title"])

    print("2. Generating Voiceover...")
    await generate_voice(data["script"])

    print("3. Downloading Pixabay Video...")
    download_pixabay_video()

    print("4. Rendering Final Short...")
    create_final_short(data["script"])

    print("5. Uploading to YouTube Shorts...")
    upload_to_youtube("final_short.mp4", data["title"], data["description"])

if __name__ == "__main__":
    asyncio.run(main())

