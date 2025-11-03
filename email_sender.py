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

# ========================
# CONFIG
# ========================
SENDER = "example@gmail.com"
SERVICE_NAME = "bulk_email_sender"
LOCAL_PW_FILE = Path.home() / ".bulk_email_pw"
TEMPLATE_DIR = Path(__file__).parent / "templates"
DEFAULT_PREVIEW_PORT = 8000
MAX_PORT_TRIES = 10  # try ports 8000–8009

# ========================
# PASSWORD HANDLING
# ========================
try:
    import keyring
    KEYRING_AVAILABLE = True
except Exception:
    KEYRING_AVAILABLE = False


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
            print("✅ Password saved securely.")
            return
        except Exception:
            pass
    LOCAL_PW_FILE.write_text(pw)
    LOCAL_PW_FILE.chmod(0o600)
    print(f"✅ Password saved locally in {LOCAL_PW_FILE}")


def delete_password():
    if KEYRING_AVAILABLE:
        try:
            keyring.delete_password(SERVICE_NAME, SENDER)
        except Exception:
            pass
    if LOCAL_PW_FILE.exists():
        LOCAL_PW_FILE.unlink()
    print("🗑️ Deleted stored password.")


# ========================
# PASSWORD SETUP
# ========================
if "--reset" in sys.argv:
    delete_password()

password = get_saved_password()
if not password:
    password = getpass(f"Enter app password for {SENDER}: ")
    save_password(password)

print(f"\n📨 Using sender: {SENDER}\n")

# ========================
# LOAD RECEIVERS
# ========================
try:
    with open("receivers.json", "r", encoding="utf-8") as f:
        receivers = json.load(f)
except FileNotFoundError:
    raise SystemExit("❌ receivers.json not found.")
except json.JSONDecodeError as e:
    raise SystemExit(f"❌ Invalid JSON file: {e}")

print(f"Loaded {len(receivers)} recipient(s).")

# ========================
# LOAD TEMPLATES
# ========================
if not TEMPLATE_DIR.exists():
    raise SystemExit(f"❌ Template folder not found: {TEMPLATE_DIR}")

templates = sorted(TEMPLATE_DIR.glob("*.html"))
if not templates:
    raise SystemExit("❌ No .html templates found.")


def extract_subject(html):
    m = re.search(r"<!--\s*subject\s*:\s*(.*?)\s*-->", html, re.IGNORECASE)
    return m.group(1).strip() if m else "(no subject found)"


def start_preview_server(chosen):
    """Run live preview server for selected template (with auto port fallback)"""
    last_mtime = os.path.getmtime(chosen)

    class ReusableTCPServer(socketserver.TCPServer):
        allow_reuse_address = True

    class TemplateHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            nonlocal last_mtime
            try:
                if self.path == "/check":
                    current_mtime = os.path.getmtime(chosen)
                    changed = current_mtime != last_mtime
                    last_mtime = current_mtime
                    self.send_response(200)
                    self.send_header("Content-type", "text/plain")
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
                reload_js = """
                <script>
                setInterval(() => {
                    fetch('/check').then(r => r.text()).then(t => {
                        if (t === 'changed') location.reload();
                    });
                }, 2000);
                </script>
                """
                full_html = f"<title>{subject}</title>{rendered}{reload_js}"
                self.send_response(200)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(full_html.encode("utf-8"))
            except (ConnectionAbortedError, BrokenPipeError):
                pass

    os.chdir(str(TEMPLATE_DIR))

    # === Port Fallback Logic ===
    port = DEFAULT_PREVIEW_PORT
    for i in range(MAX_PORT_TRIES):
        try:
            httpd = ReusableTCPServer(("127.0.0.1", port), TemplateHandler)
            break
        except OSError:
            port += 1
    else:
        raise SystemExit("❌ No available ports found (8000–8009).")

    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


# ========================
# MAIN LOOP
# ========================
while True:
    print("\nAvailable Templates:")
    for i, tpl in enumerate(templates, start=1):
        subj = extract_subject(tpl.read_text(encoding="utf-8"))
        print(f"  [{i}] {tpl.name}  →  Subject: {subj}")

    choice = input(f"\n🔍 Select template to preview (1-{len(templates)}) or 'q' to quit: ").strip()
    if choice.lower() == "q":
        print("👋 Exiting.")
        sys.exit()

    if not choice.isdigit() or not (1 <= int(choice) <= len(templates)):
        print("❌ Invalid choice.")
        continue

    chosen = templates[int(choice) - 1]
    server, port = start_preview_server(chosen)
    print(f"\n🌐 Starting live preview for '{chosen.name}' → http://127.0.0.1:{port}/")
    webbrowser.open(f"http://127.0.0.1:{port}/")

    input("\n👀 You can edit template — it will auto-reload. Press Enter when ready to continue...\n")

    html_raw = chosen.read_text(encoding="utf-8")
    subject_match = re.search(r"<!--\s*subject\s*:\s*(.*?)\s*-->", html_raw, re.IGNORECASE)
    subject_template = subject_match.group(1).strip() if subject_match else "(no subject)"
    html_clean = re.sub(r"<!--\s*subject\s*:.*?-->", "", html_raw, flags=re.IGNORECASE | re.DOTALL)

    print(f"\n✅ Selected {chosen.name}")
    print(f"   Subject: {subject_template}")
    confirm = input("Send using this template? (y/n): ").strip().lower()

    server.shutdown()
    time.sleep(0.5)  # let port close properly

    if confirm != "y":
        print("↩️ Returning to template selection...")
        continue

    # --- SEND EMAILS ---
    html_t = Template(html_clean)
    subject_t = Template(subject_template)
    plain_file = TEMPLATE_DIR / "plain.txt"
    plain_t = Template(plain_file.read_text(encoding="utf-8")) if plain_file.exists() else None

    context_common = {
        "expiry": "November 15, 2025",
        "discount": "30%",
        "link": "https://dasi.click"
    }

    for i, r in enumerate(receivers, start=1):
        if isinstance(r, str):
            name = "Friend"
            to_email = r
        else:
            name = r.get("name", "Friend")
            to_email = r.get("email")

        if not to_email:
            print(f"⚠️ Skipping invalid receiver #{i}")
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
            print(f"✅ ({i}/{len(receivers)}) Sent to {to_email} — Subject: {subject}")
        except Exception as e:
            print(f"❌ ({i}/{len(receivers)}) Failed to {to_email}: {e}")

    print("\n🎉 Emails sent successfully!\n")
    again = input("Do you want to send another template? (y/n): ").strip().lower()
    if again != "y":
        print("👋 Exiting.")
        break
