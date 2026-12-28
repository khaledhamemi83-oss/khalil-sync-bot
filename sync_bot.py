import telebot
import requests
import re
import os
from threading import Thread
from http.server import HTTPServer, BaseHTTPRequestHandler

BOT_TOKEN = "9271829731:AAEjDSCV-ebAe7GcFXWKIg-tFNHegtJ-EwI"
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://onrender.com")
DB_HOST = ".".join(["cinema-2d1bc-default-rtdb", "firebaseio", "com"])
FIREBASE_URL = f"https://{DB_HOST}/cartoons"

bot = telebot.TeleBot(BOT_TOKEN)

class StreamHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/stream/"):
            file_id = self.path.split("/stream/")[1]
            try:
                file_info = bot.get_file(file_id)
                tg_base = "https://api." + "telegram.org"
                tg_url = f"{tg_base}/file/bot{BOT_TOKEN}/{file_info.file_path}"
                headers = {}
                if "Range" in self.headers:
                    headers["Range"] = self.headers["Range"]
                r = requests.get(tg_url, headers=headers, stream=True)
                self.send_response(r.status_code)
                for k, v in r.headers.items():
                    if k.lower() in ["content-type", "content-length", "content-range", "accept-ranges"]:
                        self.send_header(k, v)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                for chunk in r.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        self.wfile.write(chunk)
            except Exception:
                self.send_response(500)
                self.end_headers()
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Sync & Stream Bot is Active!")

def run_web():
    port = int(os.environ.get("PORT", 8080))
    HTTPServer(("0.0.0.0", port), StreamHandler).serve_forever()

@bot.channel_post_handler(content_types=['video', 'document'])
def handle_video_post(message):
    caption = message.caption or ""
    media = message.video or message.document
    if not media:
        return

    stream_url = f"{RENDER_URL}/stream/{media.file_id}"
    first_line = caption.split('\n')[0].strip()

    season_match = re.search(r'(?:موسم|الموسم|جزء|الجزء)\s*(\d+)', first_line)
    season_num = season_match.group(1) if season_match else "1"

    ep_match = re.search(r'(?:حلقه|حلقة|الحلقه|الحلقة)\s*(\d+)', first_line)
    ep_num = ep_match.group(1) if ep_match else "1"

    cartoon_name = re.sub(r'(?:موسم|الموسم|جزء|الجزء|حلقه|حلقة|الحلقه|الحلقة)\s*\d+', '', first_line).strip()
    cartoon_name = re.sub(r'[-–—]+$', '', cartoon_name).strip()
    if not cartoon_name:
        cartoon_name = "كرتون عام"

    target_url = f"{FIREBASE_URL}/{cartoon_name}/seasons/{season_num}/{ep_num}.json"
    requests.put(target_url, json=stream_url)
    bot.send_message(message.chat.id, f"✅ تم الربط التلقائي:\n{stream_url}")

Thread(target=run_web).start()
bot.infinity_polling()
