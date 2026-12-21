import telebot
import requests
import re
import os
from threading import Thread
from http.server import HTTPServer, BaseHTTPRequestHandler

BOT_TOKEN = "8812110661:AAETrgk0I-S3gaBRJ8rn4xYi7bBdGBq-PqA"
DB_HOST = ".".join(["cinema-2d1bc-default-rtdb", "firebaseio", "com"])
FIREBASE_URL = f"https://{DB_HOST}/cartoons"

bot = telebot.TeleBot(BOT_TOKEN)

class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Sync Bot is Active!")

def run_web():
    port = int(os.environ.get("PORT", 8080))
    HTTPServer(("0.0.0.0", port), SimpleHandler).serve_forever()

@bot.channel_post_handler(content_types=['text'])
def handle_channel_post(message):
    text = message.text
    url_match = re.search(r'(https?://[^\s]+\.mp4)', text)
    if not url_match:
        return
    
    video_url = url_match.group(1)
    first_line = text.split('\n')[0].strip()
    
    season_match = re.search(r'(?:موسم|الموسم|جزء|الجزء)\s*(\d+)', first_line)
    season_num = season_match.group(1) if season_match else "1"
    
    ep_match = re.search(r'(?:حلقه|حلقة|الحلقه|الحلقة)\s*(\d+)', first_line)
    ep_num = ep_match.group(1) if ep_match else "1"
    
    cartoon_name = re.sub(r'(?:موسم|الموسم|جزء|الجزء|حلقه|حلقة|الحلقه|الحلقة)\s*\d+', '', first_line).strip()
    if not cartoon_name:
        cartoon_name = "كرتون عام"

    target_url = f"{FIREBASE_URL}/{cartoon_name}/seasons/{season_num}/{ep_num}.json"
    requests.put(target_url, json=video_url)

Thread(target=run_web).start()
bot.infinity_polling()
