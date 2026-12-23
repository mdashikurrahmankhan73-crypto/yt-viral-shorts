import os
import json
import math
import random
import asyncio
import subprocess
import textwrap
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from google import genai
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
YT_TOKEN_JSON = os.environ["YT_TOKEN_JSON"]

CHANNEL_WATERMARK = "@djashbangladesh7983"

def get_bengali_font(size):
    try:
        out = subprocess.check_output(["fc-list", ":lang=bn", "file"]).decode("utf-8")
        for line in out.splitlines():
            font_path = line.split(":")[0].strip()
            if font_path.endswith(".ttf"):
                return ImageFont.truetype(font_path, size)
    except Exception:
        pass
    return ImageFont.load_default()

def generate_horror_islamic_story():
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = """
    তুমি একজন জনপ্রিয় বাংলা ভৌতিক ও অলৌকিক গল্পকার।
    রাতের অন্ধকারে নির্জন রাস্তা দিয়ে হেঁটে যাওয়ার সময় ভয়ংকর অশরীরী ছায়া বা জিনের মুখোমুখি হওয়া এবং অন্তর থেকে 'আস্তাগফিরুল্লাহ' পাঠ করার পর সেই ভৌতিক ছায়া পুড়ে ছাই হয়ে যাওয়ার একটি লোমহর্ষক ও শিক্ষণীয় ছোট গল্প লেখো।
    
    নিয়মাবলি:
    ১. গল্পটি ১৪০ থেকে ১৬০ বাংলা শব্দের মধ্যে হবে (যাতে পড়তে প্রায় ৫০-৫৫ সেকেন্ড সময় লাগে)।
    ২. শুরুতেই ভয়ংকর রাতের পরিবেশ দিয়ে শুরু করবে এবং মাঝে অবশ্যই 'আস্তাগফিরুল্লাহ' শব্দটি কয়েকবার ব্যবহার করবে।
    ৩. কোনো ইমোজি বা স্টার চিহ্ন (*) দেবে না।
    ৪. নিচের ফরম্যাটে শুধুমাত্র valid JSON রিটার্ন করো:
    {
      "title": "আস্তাগফিরুল্লাহ | রাতের ভয়ংকর ভৌতিক অভিজ্ঞতা | Bangla Horror Story #Shorts",
      "script": "সম্পূর্ণ বাংলা গল্পটি এখানে",
      "description": "রাতের আঁধারে ভয়ংকর বিপদ থেকে বাঁচার আমল। গল্পটি কেমন লাগল কমেন্টে জানান। #Astagfirullah #BanglaBhuterGolpo #HorrorAnimation #Shorts"
    }
    """
    res = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    text = res.text.strip()
    if text.startswith("```json"):
        text = text[7:-3].strip()
    elif text.startswith("```"):
        text = text[3:-3].strip()
    return json.loads(text)

async def generate_voice_and_horror_sfx(script_text, final_audio="final_audio.mp3"):
    communicate = edge_tts.Communicate(
        script_text,
        voice="bn-BD-PradeepNeural",
        rate="-4%",
        pitch="-5Hz"
    )
    await communicate.save("raw_voice.mp3")

    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", "raw_voice.mp3"
    ])
    duration = float(probe.strip()) + 1.5

    cmd = [
        "ffmpeg", "-y",
        "-i", "raw_voice.mp3",
        "-f", "lavfi", "-i", f"anoisesrc=d={duration}:c=brown:r=44100:a=0.18",
        "-f", "lavfi", "-i", f"sine=f=55:d={duration}",
        "-filter_complex",
        "[1:a]lowpass=f=320,tremolo=f=0.4:d=0.6[wind];"
        "[2:a]volume=0.12,tremolo=f=1.5:d=0.8[drone];"
        "[0:a]volume=1.35[voice];"
        "[voice][wind][drone]amix=inputs=3:duration=first:dropout_transition=2[out]",
        "-map", "[out]", "-c:a", "libmp3lame", "-q:a", "2", final_audio
    ]
    subprocess.run(cmd, check=True)
    return duration

def draw_character_and_monster(draw, frame_idx, width, height):
    walk_cycle = math.sin(frame_idx * 0.35)
    bob_y = abs(math.cos(frame_idx * 0.35)) * 10
    
    char_x = width // 2 + 40
    ground_y = int(height * 0.76)
    base_y = int(ground_y - bob_y)

    monster_x = char_x - 230 + int(math.sin(frame_idx * 0.1) * 15)
    monster_y = base_y - 210 + int(math.cos(frame_idx * 0.15) * 12)
    
    for r_off, col in [(135, (25, 18, 38)), (110, (15, 10, 22))]:
        draw.ellipse([monster_x - r_off, monster_y - r_off, monster_x + r_off, monster_y + r_off], fill=col)
    
    for angle_deg in range(-140, 20, 28):
        rad = math.radians(angle_deg + math.sin(frame_idx * 0.2) * 5)
        sx = monster_x + int(math.cos(rad) * 125)
        sy = monster_y + int(math.sin(rad) * 125)
        draw.ellipse([sx - 24, sy - 24, sx + 24, sy + 24], fill=(20, 12, 28))
        draw.ellipse([sx - 8, sy - 6, sx - 1, sy + 2], fill=(255, 40, 40))
        draw.ellipse([sx + 2, sy - 6, sx + 9, sy + 2], fill=(255, 40, 40))

    draw.ellipse([monster_x + 20, monster_y - 30, monster_x + 42, monster_y - 12], fill=(255, 30, 30))
    draw.ellipse([monster_x + 55, monster_y - 25, monster_x + 75, monster_y - 8], fill=(255, 30, 30))

    leg_swing = int(walk_cycle * 35)
    draw.line([char_x, base_y - 90, char_x - leg_swing, ground_y - 10], fill=(220, 220, 230), width=18)
    draw.ellipse([char_x - leg_swing - 12, ground_y - 18, char_x - leg_swing + 22, ground_y], fill=(40, 40, 45))
    draw.line([char_x, base_y - 90, char_x + leg_swing, ground_y - 10], fill=(240, 240, 250), width=18)
    draw.ellipse([char_x + leg_swing - 12, ground_y - 18, char_x + leg_swing + 22, ground_y], fill=(50, 50, 55))

    draw.polygon([
        (char_x - 32, base_y - 210),
        (char_x + 32, base_y - 210),
        (char_x + 45, base_y - 75),
        (char_x - 45, base_y - 75)
    ], fill=(45, 125, 165))

    arm_swing = int(-walk_cycle * 30)
    draw.line([char_x, base_y - 195, char_x + arm_swing, base_y - 120], fill=(35, 105, 140), width=16)
    draw.ellipse([char_x + arm_swing - 10, base_y - 128, char_x + arm_swing + 10, base_y - 108], fill=(235, 195, 160))

    head_y = base_y - 245
    draw.ellipse([char_x - 28, head_y - 28, char_x + 28, head_y + 28], fill=(235, 195, 160))
    draw.chord([char_x - 26, head_y - 5, char_x + 28, head_y + 34], start=0, end=180, fill=(30, 30, 35))
    draw.ellipse([char_x + 8, head_y - 10, char_x + 16, head_y - 2], fill=(20, 20, 20))
    draw.chord([char_x - 28, head_y - 42, char_x + 28, head_y - 8], start=180, end=360, fill=(250, 250, 255))

def render_animated_video(script_text, duration, audio_path="final_audio.mp3", output_video="animated_horror.mp4"):
    width, height = 1080, 1920
    fps = 24
    total_frames = int(duration * fps)

    title_font = get_bengali_font(88)
    sub_font = get_bengali_font(46)
    wm_font = get_bengali_font(30)

    words = script_text.split()
    chunk_size = 7
    chunks = [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)]
    frames_per_chunk = max(1, total_frames // max(1, len(chunks)))

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{width}x{height}", "-pix_fmt", "rgb24", "-r", str(fps),
        "-i", "-",
        "-i", audio_path,
        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", output_video
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for f_idx in range(total_frames):
        img = Image.new("RGB", (width, height), (28, 22, 48))
        draw = ImageDraw.Draw(img)

        draw.rectangle([0, int(height * 0.45), width, int(height * 0.76)], fill=(42, 34, 68))
        draw.ellipse([140, 240, 270, 370], fill=(245, 240, 210))
        draw.ellipse([170, 230, 290, 360], fill=(28, 22, 48))

        cloud_x = (width - (f_idx * 2) % (width + 400))
        draw.ellipse([cloud_x, 320, cloud_x + 260, 400], fill=(55, 46, 85))
        draw.ellipse([cloud_x + 80, 295, cloud_x + 320, 390], fill=(55, 46, 85))

        ground_y = int(height * 0.76)
        for t in range(5):
            tx = (t * 280 - (f_idx * 6)) % (width + 200) - 100
            draw.rectangle([tx - 12, ground_y - 120, tx + 12, ground_y], fill=(25, 20, 35))
            draw.ellipse([tx - 65, ground_y - 210, tx + 65, ground_y - 90], fill=(28, 45, 42))

        draw.rectangle([0, ground_y, width, height], fill=(48, 52, 62))
        draw.rectangle([0, ground_y, width, ground_y + 16], fill=(85, 90, 105))
        for r in range(6):
            rx = (r * 220 - (f_idx * 14)) % (width + 200) - 100
            draw.rectangle([rx, ground_y + 110, rx + 110, ground_y + 126], fill=(160, 165, 175))

        draw_character_and_monster(draw, f_idx, width, height)

        header_text = "আস্তাগফিরুল্লাহ"
        bbox = draw.textbbox((0, 0), header_text, font=title_font)
        tw = bbox[2] - bbox[0]
        hx = (width - tw) // 2
        draw.text((hx + 4, 154), header_text, font=title_font, fill=(0, 0, 0))
        draw.text((hx, 150), header_text, font=title_font, fill=(255, 245, 220))

        chunk_idx = min(len(chunks) - 1, f_idx // frames_per_chunk)
        sub_text = "\n".join(textwrap.wrap(chunks[chunk_idx], width=26))
        sbbox = draw.multiline_textbbox((0, 0), sub_text, font=sub_font, align="center")
        sw = sbbox[2] - sbbox[0]
        sh = sbbox[3] - sbbox[1]
        sx = (width - sw) // 2
        sy = int(height * 0.44)
        draw.rounded_rectangle([sx - 25, sy - 18, sx + sw + 25, sy + sh + 18], radius=20, fill=(15, 12, 25))
        draw.multiline_text((sx, sy), sub_text, font=sub_font, fill=(255, 255, 255), align="center")

        draw.text((width // 2 - 160, height - 110), CHANNEL_WATERMARK, font=wm_font, fill=(180, 180, 195))

        proc.stdin.write(img.tobytes())

    proc.stdin.close()
    proc.wait()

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
            "tags": ["Astagfirullah", "Bangla Bhuter Golpo", "Horror Animation", "Bangla Golpo", "Shorts"],
            "categoryId": "24"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    print("Animated Horror Video Published! Video ID:", response.get("id"))

async def main():
    print("1. Generating Bangla Horror & Astagfirullah Story...")
    data = generate_horror_islamic_story()
    print("Title:", data["title"])

    print("2. Generating Bengali Voice + Horror Wind/Drone SFX...")
    duration = await generate_voice_and_horror_sfx(data["script"])

    print("3. Rendering Custom 2D Walking Character Animation...")
    render_animated_video(data["script"], duration)

    print("4. Uploading to YouTube...")
    upload_to_youtube("animated_horror.mp4", data["title"], data["description"])

if __name__ == "__main__":
    asyncio.run(main())

    
