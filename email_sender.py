__version__ = "1.0"
__author__ = "MS Coder"

import json
import smtplib
from email.message import EmailMessage
from getpass import getpass
from jinja2 import Template
from premailer import transform
from pathlib import Path
import re
import sys
import http.server
import socketserver
import threading
import webbrowser
import os
import time

# ==============================================================
# 🎨 Color Utility
# ==============================================================
def colorize(text, color):
    colors = {
        "GREEN": "\033[32m",
        "GREEN_BOLD": "\033[1;32m",
        "YELLOW": "\033[33m",
        "YELLOW_BOLD": "\033[1;33m",
        "RED": "\033[31m",
        "RED_BOLD": "\033[1;31m",
        "CYAN_BOLD": "\033[1;36m",
        "MAGENTA_BOLD": "\033[1;35m",
        "RESET": "\033[0m"
    }
    return f"{colors.get(color,'')}{text}{colors['RESET']}"

# ==============================================================
# 🏷️ Banner & Version Info
# ==============================================================
def banner():
    print(colorize("\n═══════════════════════════════════════════════════════════════════════", "GREEN"))
    print(colorize("\n···············································································", "GREEN"))
    print(colorize(":.###....###...######.............######....#######..#########...########..########............................:", "RED"))
    print(colorize(":.####..####..##....##...........##....##..##.....##..##.....##..##........##.....##.........................:", "RED"))
    print(colorize(":.##..##..##..##.................##........##.....##..##.....##..##........##.....##...........................:", "RED"))
    print(colorize(":.##..#...##...######............##........##.....##..##.....##..#####.....##.####.............................:", "RED"))
    print(colorize(":.##......##........##...........##........##.....##..##.....##..##........##....##...............................:", "RED"))
    print(colorize(":.##......##..##....##...........##....##..##.....##..##.....##..##........##.....##..............................:", "RED"))
    print(colorize(":.##......##...######.............######....#######..#########...########..##.....##..........................:", "RED"))
    print(colorize("·················································································", "GREEN"))

    print(colorize("═══════════════════════════════════════════════════════════════════════", "GREEN"))
    print(colorize(f"Gmail Bulk Email Bot  |  Version: {__version__}  |  Author: {__author__}", "YELLOW_BOLD"))
    print(colorize("═══════════════════════════════════════════════════════════════════════\n", "GREEN"))

# ==============================================================
# ⚠️ Warning Box
# ==============================================================
def show_warning():
    warning = """
⚠️  WARNING — READ BEFORE USE ⚠️

This script sends bulk emails using your Gmail account.
• Only use this for educational or business-approved testing.
• Never spam or violate Gmail policies.
• Use a Gmail App Password (not your main password).
• Keep receivers.json secure (contains user data).
• Please reload page 2 times or at least once for preview the template.
• Ensure that run with Terminal of any IDEs.
"""
    lines = warning.strip().splitlines()
    width = max(len(line) for line in lines) + 6
    print(colorize("=" * width, "RED_BOLD"))
    for line in lines:
        print(colorize("| " + line.ljust(width - 4) + " |", "RED_BOLD"))
    print(colorize("=" * width, "RED_BOLD"))
    choice = input(colorize("Press ENTER to continue or type 'exit' to quit: ", "YELLOW_BOLD")).strip().lower()
    if choice == "exit":
        print(colorize("👋 Exiting program safely...", "GREEN_BOLD"))
        sys.exit(0)

# ==============================================================
# 🧠 Configurations
# ==============================================================
SENDER = "example@gmail.com"
SERVICE_NAME = "bulk_email_sender"
LOCAL_PW_FILE = Path.home() / ".bulk_email_pw"
TEMPLATE_DIR = Path(__file__).parent / "templates"
DEFAULT_PREVIEW_PORT = 8000
MAX_PORT_TRIES = 10

try:
    import keyring
    KEYRING_AVAILABLE = True
except Exception:
    KEYRING_AVAILABLE = False

# ==============================================================
# 🔐 Password Handling
# ==============================================================
def get_saved_password():
    if KEYRING_AVAILABLE:
        pw = keyring.get_password(SERVICE_NAME, SENDER)
        if pw:
            return pw
    if LOCAL_PW_FILE.exists():
        return LOCAL_PW_FILE.read_text().strip()
    return None

def save_password(pw):
    if KEYRING_AVAILABLE:
        try:
            keyring.set_password(SERVICE_NAME, SENDER, pw)
            print(colorize("✅ Password saved securely in system keyring.", "GREEN_BOLD"))
            return
        except Exception:
            pass
    LOCAL_PW_FILE.write_text(pw)
    LOCAL_PW_FILE.chmod(0o600)
    print(colorize(f"✅ Password saved locally in {LOCAL_PW_FILE}", "GREEN_BOLD"))

def delete_password():
    if KEYRING_AVAILABLE:
        try:
            keyring.delete_password(SERVICE_NAME, SENDER)
        except Exception:
            pass
    if LOCAL_PW_FILE.exists():
        LOCAL_PW_FILE.unlink()
    print(colorize("🗑️ Deleted stored password.", "YELLOW_BOLD"))

# ==============================================================
# 🚀 Startup
# ==============================================================
if __name__ == "__main__":
    banner()
    show_warning()

    if "--reset" in sys.argv:
        delete_password()

    password = get_saved_password()
    if not password:
        password = getpass(colorize(f"🔑 Enter app password for {SENDER}: ", "YELLOW_BOLD"))
        save_password(password)

    print(colorize(f"\n📨 Using sender: {SENDER}\n", "CYAN_BOLD"))

# ==============================================================
# 📋 Load Receivers
# ==============================================================
    try:
        with open("receivers.json", "r", encoding="utf-8") as f:
            receivers = json.load(f)
    except FileNotFoundError:
        raise SystemExit(colorize("❌ receivers.json not found.", "RED_BOLD"))
    except json.JSONDecodeError as e:
        raise SystemExit(colorize(f"❌ Invalid JSON file: {e}", "RED_BOLD"))

    print(colorize(f"📂 Loaded {len(receivers)} recipient(s).", "GREEN_BOLD"))

# ==============================================================
# 🧩 Load Templates
# ==============================================================
    if not TEMPLATE_DIR.exists():
        raise SystemExit(colorize(f"❌ Template folder not found: {TEMPLATE_DIR}", "RED_BOLD"))

    templates = sorted(TEMPLATE_DIR.glob("*.html"))
    if not templates:
        raise SystemExit(colorize("❌ No .html templates found in templates folder.", "RED_BOLD"))

    def extract_subject(html):
        m = re.search(r"<!--\s*subject\s*:\s*(.*?)\s*-->", html, re.IGNORECASE)
        return m.group(1).strip() if m else "(no subject found)"

# ==============================================================
# 🌐 Live Preview Server
# ==============================================================
    def start_preview_server(chosen):
        last_mtime = os.path.getmtime(chosen)

        class ReusableTCPServer(socketserver.TCPServer):
            allow_reuse_address = True

        class TemplateHandler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self):
                nonlocal last_mtime
                try:
                    if self.path == "/check":
                        current_mtime = os.path.getmtime(chosen)
                        changed = current_mtime != last_mtime
                        last_mtime = current_mtime
                        self.send_response(200)
                        self.end_headers()
                        self.wfile.write(("changed" if changed else "ok").encode())
                        return

                    html_raw = chosen.read_text(encoding="utf-8")
                    subject = extract_subject(html_raw)
                    html_clean = re.sub(r"<!--\s*subject\s*:.*?-->", "", html_raw,
                                        flags=re.IGNORECASE | re.DOTALL)
                    context = {
                        "name": "Preview User",
                        "discount": "30%",
                        "expiry": "November 15, 2025",
                        "link": "https://dasi.click"
                    }
                    rendered = Template(html_clean).render(**context)
                    reload_js = "<script>setInterval(()=>fetch('/check').then(r=>r.text()).then(t=>{if(t==='changed')location.reload();}),2000);</script>"
                    full_html = f"<title>{subject}</title>{rendered}{reload_js}"
                    self.send_response(200)
                    self.send_header("Content-type", "text/html")
                    self.end_headers()
                    self.wfile.write(full_html.encode("utf-8"))
                except (ConnectionAbortedError, BrokenPipeError):
                    pass

        os.chdir(str(TEMPLATE_DIR))
        port = DEFAULT_PREVIEW_PORT
        for i in range(MAX_PORT_TRIES):
            try:
                httpd = ReusableTCPServer(("127.0.0.1", port), TemplateHandler)
                break
            except OSError:
                port += 1
        else:
            raise SystemExit(colorize("❌ No available ports found (8000–8009).", "RED_BOLD"))

        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        return httpd, port

# ==============================================================
# 🧠 MAIN LOOP
# ==============================================================
    while True:
        print(colorize("\nAvailable Templates:", "YELLOW_BOLD"))
        for i, tpl in enumerate(templates, start=1):
            subj = extract_subject(tpl.read_text(encoding="utf-8"))
            print(colorize(f"  [{i}] {tpl.name} → Subject: {subj}", "GREEN"))

        choice = input(colorize(f"\n🔍 Select template (1-{len(templates)}) or 'q' to quit: ", "YELLOW_BOLD")).strip()
        if choice.lower() == "q":
            print(colorize("👋 Exiting.", "GREEN_BOLD"))
            sys.exit()

        if not choice.isdigit() or not (1 <= int(choice) <= len(templates)):
            print(colorize("❌ Invalid choice.", "RED_BOLD"))
            continue

        chosen = templates[int(choice) - 1]
        server, port = start_preview_server(chosen)
        print(colorize(f"\n🌐 Live preview started for '{chosen.name}' → http://127.0.0.1:{port}/", "CYAN_BOLD"))
        webbrowser.open(f"http://127.0.0.1:{port}/")

        input(colorize("\n👀 Edit template freely — auto reloads. Press Enter when ready to send...\n", "YELLOW_BOLD"))
        server.shutdown()
        time.sleep(0.5)

        html_raw = chosen.read_text(encoding="utf-8")
        subject_match = re.search(r"<!--\s*subject\s*:\s*(.*?)\s*-->", html_raw, re.IGNORECASE)
        subject_template = subject_match.group(1).strip() if subject_match else "(no subject)"
        html_clean = re.sub(r"<!--\s*subject\s*:.*?-->", "", html_raw, flags=re.IGNORECASE | re.DOTALL)

        print(colorize(f"\n✅ Selected: {chosen.name}", "GREEN_BOLD"))
        print(colorize(f"📌 Subject: {subject_template}", "CYAN_BOLD"))
        confirm = input(colorize("Send using this template? (y/n): ", "YELLOW_BOLD")).strip().lower()
        if confirm != "y":
            print(colorize("↩️ Returning to template selection...", "YELLOW"))
            continue

        # ==============================================================
        # ✉️ Sending Emails
        # ==============================================================
        html_t = Template(html_clean)
        subject_t = Template(subject_template)
        plain_file = TEMPLATE_DIR / "plain.txt"
        plain_t = Template(plain_file.read_text(encoding="utf-8")) if plain_file.exists() else None

        context_common = {"expiry": "Nov 15, 2025", "discount": "30%", "link": "https://dasi.click"}

        for i, r in enumerate(receivers, start=1):
            name = r.get("name", "Friend") if isinstance(r, dict) else "Friend"
            to_email = r.get("email") if isinstance(r, dict) else r
            if not to_email:
                print(colorize(f"⚠️ Skipping invalid receiver #{i}", "YELLOW_BOLD"))
                continue

            context = {**context_common, "name": name}
            html_rendered = html_t.render(**context)
            html_inlined = transform(html_rendered)
            plain_rendered = plain_t.render(**context) if plain_t else "Please view this email in HTML mode."
            subject = subject_t.render(**context)

            msg = EmailMessage()
            msg["From"] = SENDER
            msg["To"] = to_email
            msg["Subject"] = subject
            msg.set_content(plain_rendered)
            msg.add_alternative(html_inlined, subtype="html")

            try:
                with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
                    smtp.login(SENDER, password)
                    smtp.send_message(msg)
                print(colorize(f"✅ ({i}/{len(receivers)}) Sent to {to_email} — {subject}", "GREEN"))
            except Exception as e:
                print(colorize(f"❌ ({i}/{len(receivers)}) Failed to {to_email}: {e}", "RED_BOLD"))

        print(colorize("\n🎉 All emails processed successfully!\n", "CYAN_BOLD"))
        again = input(colorize("Send another template? (y/n): ", "YELLOW_BOLD")).strip().lower()
        if again != "y":
            print(colorize("👋 Exiting Bulk Email Sender. Goodbye!", "GREEN_BOLD"))
            break
