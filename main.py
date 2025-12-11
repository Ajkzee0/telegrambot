import asyncio
import logging
import os
import re
from pyrogram import Client
from pyrogram.types import InputMediaPhoto, InputMediaVideo, InputMediaDocument, InputMediaAudio
from pyrogram.errors import FloodWait
from aiohttp import web  # NEW: Required for Web Server

# --- 🚀 Configuration ---
API_ID = 26033111 
API_HASH = "a95831b9985535cb5e9c1426b92b2d21"
BOT_TOKEN = "8129215434:AAHMcG09JScViR7yR-Edm11Wpgv5qf4qliY" 

# Destination Channels
DESTINATION_CHANNELS = [
    "@Proxy_xyzz",
    "@Mtproxiesproxy",
    "@Proxyprovider1",
    "@MTProt_xyz"
]

# Universal Tag Replacement
TARGET_TAG = "@MTProt_xyz"
# -----------------------------------

# Create downloads folder
if not os.path.exists("downloads"):
    os.makedirs("downloads")

logging.basicConfig(level=logging.INFO)
user_app = Client("user_session", api_id=API_ID, api_hash=API_HASH)
bot_app = Client("bot_session", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)

VALID_TARGETS = []
LAST_MESSAGE_IDS = {} 
PROCESSED_GROUPS = {} 

# --- 🌍 NEW: Keep-Alive Web Server ---
routes = web.RouteTableDef()

@routes.get("/", allow_head=True)
async def root_route_handler(request):
    return web.Response(text="Bot is Running 24/7!", status=200)

async def web_server():
    web_app = web.Application(client_max_size=30000000)
    web_app.add_routes(routes)
    return web_app
# -------------------------------------

def get_sources():
    """Reads source.txt"""
    sources = []
    try:
        if os.path.exists("source.txt"):
            with open("source.txt", "r") as f:
                for line in f:
                    clean = line.strip()
                    if clean:
                        try:
                            sources.append(int(clean))
                        except ValueError:
                            sources.append(clean)
        return sources
    except:
        return []

def process_text(text):
    """Replaces tags in text"""
    if not text: return ""
    if "@" in text:
        return re.sub(r'@\w+', TARGET_TAG, text)
    return text

async def send_media_group_safe(chat_id, media_group):
    """Sends albums safely"""
    try:
        await bot_app.send_media_group(chat_id, media_group)
        print(f"   ✅ Album sent to {chat_id}", flush=True)
    except FloodWait as e:
        await asyncio.sleep(e.value)
        await send_media_group_safe(chat_id, media_group)
    except Exception as e:
        print(f"   ❌ Album Failed for {chat_id}: {e}", flush=True)

async def handle_album(client, message, group_id):
    """Handles Albums (Multiple Photos/Videos)"""
    if group_id in PROCESSED_GROUPS:
        return
    PROCESSED_GROUPS[group_id] = True
    print(f"📦 ALBUM DETECTED. Processing...", flush=True)

    await asyncio.sleep(4) 
    
    downloaded_files = [] 

    try:
        group_messages = await client.get_media_group(message.chat.id, message.id)
        group_messages.sort(key=lambda x: x.id) 
        
        media_list = []
        for msg in group_messages:
            caption = process_text(msg.caption or "")
            path = await client.download_media(msg) 
            downloaded_files.append(path)

            if msg.photo:
                media_list.append(InputMediaPhoto(path, caption=caption))
            elif msg.video:
                media_list.append(InputMediaVideo(path, caption=caption))
            elif msg.document:
                media_list.append(InputMediaDocument(path, caption=caption))
            elif msg.audio:
                media_list.append(InputMediaAudio(path, caption=caption))

        if media_list:
            for target in VALID_TARGETS:
                await send_media_group_safe(target, media_list)

    except Exception as e:
        print(f"⚠️ Album Error: {e}", flush=True)
    finally:
        for f in downloaded_files:
            if os.path.exists(f): os.remove(f)
        if len(PROCESSED_GROUPS) > 50: PROCESSED_GROUPS.clear()

async def handle_single_message(message):
    """Handles Single Messages with BUTTONS"""
    print(f"⚡ SINGLE MSG: {message.id}", flush=True)
    
    text = process_text(message.caption or message.text or "")
    markup = message.reply_markup 
    path = None

    try:
        if message.text:
            for target in VALID_TARGETS:
                await bot_app.send_message(target, text, reply_markup=markup, disable_web_page_preview=False)
            return

        print("   ⬇️ Downloading...", flush=True)
        path = await user_app.download_media(message)
        
        for target in VALID_TARGETS:
            try:
                if message.photo:
                    await bot_app.send_photo(target, path, caption=text, reply_markup=markup)
                elif message.video:
                    await bot_app.send_video(target, path, caption=text, reply_markup=markup)
                elif message.voice:
                    await bot_app.send_voice(target, path, caption=text, reply_markup=markup)
                elif message.audio:
                    await bot_app.send_audio(target, path, caption=text, reply_markup=markup)
                elif message.document:
                    await bot_app.send_document(target, path, caption=text, reply_markup=markup)
                elif message.video_note:
                    await bot_app.send_video_note(target, path, reply_markup=markup)
                elif message.animation:
                    await bot_app.send_animation(target, path, caption=text, reply_markup=markup)
                elif message.sticker:
                    await bot_app.send_sticker(target, path, reply_markup=markup)
                
                print(f"   ✅ Sent to {target}", flush=True)
            except FloodWait as e:
                await asyncio.sleep(e.value)
            except Exception as e:
                print(f"   ⚠️ Failed {target}: {e}", flush=True)

    except Exception as e:
        print(f"❌ Error: {e}", flush=True)
    finally:
        if path and os.path.exists(path):
            os.remove(path)

async def start_apps():
    print("Initializing...", flush=True)
    await user_app.start()
    await bot_app.start()
    
    # --- NEW: Start Web Server ---
    # This automatically finds the correct port for your Panel
    PORT = int(os.environ.get("PORT", 8080))
    app = web.AppRunner(await web_server())
    await app.setup()
    await web.TCPSite(app, "0.0.0.0", PORT).start()
    print(f"🌍 Web Server Started on Port {PORT} (Bot is Alive)", flush=True)
    # -----------------------------

    for t in DESTINATION_CHANNELS:
        try:
            chat = await bot_app.get_chat(t)
            VALID_TARGETS.append(chat.id)
            print(f"Target: {t} -> {chat.id}")
        except: 
            print(f"⚠️ Invalid Target: {t}")

    print("🚀 MONITOR STARTED", flush=True)

    while True:
        sources = get_sources()
        if not sources:
            await asyncio.sleep(10)
            continue

        for source in sources:
            try:
                if source not in LAST_MESSAGE_IDS:
                    async for m in user_app.get_chat_history(source, limit=1):
                        LAST_MESSAGE_IDS[source] = m.id
                    continue

                last_id = LAST_MESSAGE_IDS[source]
                batch = []
                
                async for m in user_app.get_chat_history(source, limit=8):
                    if m.id > last_id:
                        batch.append(m)
                
                if not batch: continue

                for m in reversed(batch):
                    if m.media_group_id:
                        await handle_album(user_app, m, m.media_group_id)
                    else:
                        await handle_single_message(m)
                    
                    if m.id > LAST_MESSAGE_IDS[source]:
                        LAST_MESSAGE_IDS[source] = m.id
            
            except Exception as e:
                print(f"⚠️ Error {source}: {e}", flush=True)

        await asyncio.sleep(2)

if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(start_apps())
