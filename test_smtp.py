import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv

# Load .env so the script uses the same credentials
load_dotenv()

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", 587))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASS = os.environ.get("SMTP_PASS", "")
TO = os.environ.get("NOTIFY_EMAIL", SMTP_USER)

msg = MIMEText("Test message from test_smtp.py", "plain")
msg["Subject"] = "SMTP Test"
msg["From"] = SMTP_USER
msg["To"] = TO

print("Using:", SMTP_HOST, SMTP_PORT, SMTP_USER, "PASS_SET=", bool(SMTP_PASS))
try:
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as s:
        s.set_debuglevel(1)
        s.starttls()
        s.login(SMTP_USER, SMTP_PASS)
        s.sendmail(SMTP_USER, [TO], msg.as_string())
    print("Email sent OK")
except Exception as e:
    print("SMTP error:", repr(e))
