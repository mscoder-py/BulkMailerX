# 💌 BulkMailerX — Smart Gmail Bulk Email Sender
[![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Made with Love](https://img.shields.io/badge/made%20with-%E2%9D%A4-red.svg)](https://github.com/mscoder-py/pytray-reminder)

> A modern, colorful, and secure Python tool to send bulk personalized emails directly via Gmail.  
> Includes a live HTML template preview server, password manager, and rich CLI interface.

---

### ⚙️ Features

✅ Send personalized bulk emails (from Gmail)  
✅ Secure password storage via `keyring` or local file  
✅ Live HTML email preview with auto-reload  
✅ Inline CSS and Jinja2 templating support  
✅ JSON-based recipient list (`receivers.json`)  
✅ Beautiful colorful CLI with banners & warnings  
✅ Supports plain text + HTML templates  
✅ Smart port fallback for preview server  

---

### ⚠️ Warning

> ⚠️ Use this script **only for legitimate and educational purposes.**  
> Spamming or unauthorized emailing violates Gmail’s Terms of Service.

🔒 **Important Notes**
- Use a **Gmail App Password** (not your main password).  
- Keep `receivers.json` secure.  
- Do not exceed Gmail’s sending limits (≈500/day).  

---

### 📂 Project Structure
```structure
BulkMailerX/
├── bulk_mailer.py # Main script
├── receivers.json # Reciever mails  
├── templates/ # Folder with email templates
│ ├── offer.html
│ ├── reminder.html
│ └── plain.txt
└── README.md
```

---

### 📦 Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/BulkMailerX.git
cd BulkMailerX

# Install dependencies
pip install -r requirements.txt
```
### Requirements

- jinja2
- premailer
- keyring
- colorama
#### Copy these commands and paste it.
```pip
pip install jinja2
pip install premailer
pip insatll keyring
pip install colorama
```
### ▶️ Usage 

#### Run the program:
```bash
python bulk_mailer.py
```


- You’ll see a banner and a security warning before starting.

**Then:**

1. Choose your template (auto-preview in browser).

2. Edit template → page reloads automatically.
3. You can also add/remove and edit templates.

4. Press Enter when ready to send.

5. All emails are sent with HTML formatting.

### 🧠Example ```receivers.json```
```example
[
    {"name": "Alice", "email": "alice@example.com"},
    {"name": "Bob", "email": "bob@example.com"},
    "charlie@example.com"
]
```
### ✉️ Template Example

- Inside templates/offer.html:
```
<!-- subject: Special Offer Just for You! -->

<html>
<body>
  <h2>Hello {{ name }},</h2>
  <p>Get an exclusive {{ discount }} discount valid until {{ expiry }}!</p>
  <a href="{{ link }}">Redeem Offer</a>
</body>
</html>
```

### 🧪 Live Preview Mode

- **The script runs a local preview server:**

1. 🌐 Starting live preview for 'offer.html' → http://127.0.0.1:8000/


2. Every time you save changes, your browser auto-refreshes the email preview.
3. First time you reload to preview template.
## 🧰 Commands

| Command | Description |
|----------|-------------|
| `python bulk_mailer.py` | Start the tool |
| `python bulk_mailer.py --reset` | Reset stored password |
| `Ctrl + C` | Stop preview server |

## 🧡 Developer Info

**Author:** MS Coder  
**Version:** 2.0  
**License:** MIT  

**Made with ❤️ in Python**

---

## 🧾 License

This project is released under the **MIT License**.  
You are free to use, modify, and distribute it — at your own risk.

<p align="center">
  <b>Made with ❤️ by <a href="https://github.com/mscoder-py">MS Coder</a></b><br>
  <sub> Version 1.0 • Built for learning, with style & responsibility 🧠 </sub>
</p>