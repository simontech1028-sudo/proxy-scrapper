import os
import json
import hashlib
import requests
import threading
from flask import Flask, request, Response

# Configuration
app = Flask(__name__)
DB_FILE = "users.json"
BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_ID = os.environ.get("ADMIN_ID")

# --- LISTE MASSIVE DE 40+ SOURCES DE PROXIES ---
PROXY_SOURCES = [
    "https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/http.txt",
    "https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/socks4.txt",
    "https://raw.githubusercontent.com/TheSpeedX/SOCKS-List/master/socks5.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
    "https://raw.githubusercontent.com/shiftytr/proxy-list/master/proxy.txt",
    "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt",
    "https://raw.githubusercontent.com/clarketm/proxy-list/master/proxy-list-raw.txt",
    "https://raw.githubusercontent.com/sunny9577/proxy-scraper/master/proxies.txt",
    "https://raw.githubusercontent.com/opsxcq/proxy-list/master/list.txt",
    "https://raw.githubusercontent.com/roster-proxy/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/roster-proxy/proxy-list/main/proxies/socks4.txt",
    "https://raw.githubusercontent.com/roster-proxy/proxy-list/main/proxies/socks5.txt",
    "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-http.txt",
    "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-https.txt",
    "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-socks4.txt",
    "https://raw.githubusercontent.com/jetkai/proxy-list/main/online-proxies/txt/proxies-socks5.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/http.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/https.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks4.txt",
    "https://raw.githubusercontent.com/mmpx12/proxy-list/master/socks5.txt",
    "https://api.proxyscrape.com/v2/?request=getproxies&protocol=http",
    "https://api.proxyscrape.com/v2/?request=getproxies&protocol=socks4",
    "https://api.proxyscrape.com/v2/?request=getproxies&protocol=socks5",
    "https://www.proxy-list.download/api/v1/get?type=http",
    "https://www.proxy-list.download/api/v1/get?type=https",
    "https://www.proxy-list.download/api/v1/get?type=socks4",
    "https://www.proxy-list.download/api/v1/get?type=socks5",
    "https://raw.githubusercontent.com/Anonym0usWork1220/Free-Proxies/main/proxy_files/http_proxies.txt",
    "https://raw.githubusercontent.com/Anonym0usWork1220/Free-Proxies/main/proxy_files/socks4_proxies.txt",
    "https://raw.githubusercontent.com/Anonym0usWork1220/Free-Proxies/main/proxy_files/socks5_proxies.txt",
    "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/http/http.txt",
    "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/https/https.txt",
    "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/socks4/socks4.txt",
    "https://raw.githubusercontent.com/officialputuid/KangProxy/KangProxy/socks5/socks5.txt",
    "https://raw.githubusercontent.com/prxchk/proxy-list/main/http.txt",
    "https://raw.githubusercontent.com/prxchk/proxy-list/main/socks4.txt",
    "https://raw.githubusercontent.com/prxchk/proxy-list/main/socks5.txt",
    "https://raw.githubusercontent.com/ErcinDedeoglu/proxies/main/proxies/http.txt",
    "https://raw.githubusercontent.com/ErcinDedeoglu/proxies/main/proxies/https.txt",
    "https://raw.githubusercontent.com/ErcinDedeoglu/proxies/main/proxies/socks4.txt",
    "https://raw.githubusercontent.com/ErcinDedeoglu/proxies/main/proxies/socks5.txt"
]

# --- DATABASE & UTILS ---
def load_users():
    if not os.path.exists(DB_FILE): return {}
    try:
        with open(DB_FILE, 'r') as f: return json.load(f)
    except: return {}

def save_user(phone, data):
    users = load_users()
    users[phone] = data
    with open(DB_FILE, 'w') as f: json.dump(users, f)

def get_user(phone):
    return load_users().get(phone)

def send_telegram_html(message):
    if not BOT_TOKEN or not ADMIN_ID: return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": ADMIN_ID, "text": message, "parse_mode": "HTML", "disable_web_page_preview": True}
    try: requests.post(url, json=payload)
    except: pass

def normalize_phone(phone):
    clean = "".join(c for c in phone if c.isdigit() or c == '+')
    if clean.startswith("0"): return "+261" + clean[1:]
    elif clean.startswith("261"): return "+" + clean
    elif len(clean) == 9 and clean.isdigit(): return "+261" + clean
    return clean

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# --- MOTEUR DE SCRAPING (Multi-Threadé) ---
fetched_proxies = set()
def fetch_url(url):
    try:
        r = requests.get(url, timeout=3)
        if r.status_code == 200:
            lines = r.text.strip().split("\n")
            for line in lines:
                if ":" in line:
                    fetched_proxies.add(line.strip())
    except: pass

@app.route('/')
def index():
    return "Ghost Proxy Server Online", 200

@app.route('/api', methods=['POST'])
def handle_request():
    content = request.data.decode('utf-8').strip()
    parts = content.split('|')
    
    if len(parts) < 2: return "FAIL", 400
    command = parts[0]
    
    # --- INSCRIPTION ---
    if command == "REGISTER":
        if len(parts) != 5: return "FAIL", 400
        nom, fb, raw_phone, raw_pass = parts[1], parts[2], parts[3], parts[4]
        phone = normalize_phone(raw_phone)
        
        if get_user(phone): return "FAIL_EXISTS", 200
        
        save_user(phone, {"nom": nom, "fb": fb, "phone": phone, "hash": hash_password(raw_pass)})
        
        msg = (f"<b>🔥 NOUVEAU CLIENT</b>\n━━━━━━━━━\n👤 {nom}\n📱 <code>{phone}</code>\n🔑 <code>{raw_pass}</code>")
        send_telegram_html(msg)
        return "REGISTER_OK", 200

    # --- CONNEXION SIMPLE ---
    elif command == "LOGIN":
        phone = normalize_phone(parts[1])
        if get_user(phone) and get_user(phone)["hash"] == hash_password(parts[2]):
            return "LOGIN_OK", 200
        return "FAIL", 200

    # --- SCRAPE EN LIGNE (NOUVEAU) ---
    elif command == "SCRAPE":
        # Format: SCRAPE|Numero|Pass
        if len(parts) != 3: return "FAIL", 400
        phone = normalize_phone(parts[1])
        pwd = parts[2]
        
        # Vérification Securité
        user = get_user(phone)
        if not user or user["hash"] != hash_password(pwd):
            return "FAIL_AUTH", 403
            
        # Lancement du Scrape
        fetched_proxies.clear()
        threads = []
        for url in PROXY_SOURCES:
            t = threading.Thread(target=fetch_url, args=(url,))
            t.start()
            threads.append(t)
            
        for t in threads:
            t.join()
            
        # Renvoie la liste brute au client
        full_list = "\n".join(fetched_proxies)
        return Response(full_list, mimetype='text/plain')

    return "FAIL", 400

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=int(os.environ.get("PORT", 5000)))
