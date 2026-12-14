"""
Dataset preparation script for FraudLens AI.

Downloads the public UCI SMS Spam Collection (CC BY 4.0) and pairs it with
a clearly-labeled supplementary multi-domain scam corpus (phishing, fake jobs,
UPI/payment fraud, fake KYC, and English/Hindi/Hinglish benign/scam messages)
while preserving strict provenance separation during evaluation.
"""

import csv
import hashlib
import io
import re
import unicodedata
import zipfile
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

DATASETS_DIR = Path(__file__).resolve().parent
RAW_DIR = DATASETS_DIR / "raw"
PROCESSED_DIR = DATASETS_DIR / "processed"

UCI_SMS_URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/00228/smsspamcollection.zip"

# Clearly labeled supplementary examples covering domains not present in UCI SMS Spam
# (fake KYC, UPI collect traps, fake Indian job offers, phishing emails, Hindi/Hinglish).
SUPPLEMENTARY_ROWS = [
    # --- High-confidence scam patterns across domains (label=1) ---
    ("URGENT: Your SBI YONO account will be suspended within 2 hours due to incomplete KYC. Update PAN & OTP at http://sbi-kyc-verify.top/login", 1, "fake_kyc", "en"),
    ("Dear customer your HDFC netbanking KYC expired today. Click bit.ly/hdfc-kyc-update and enter OTP to avoid account block.", 1, "fake_kyc", "en"),
    ("Aadhaar card update alert: Your PAN-Aadhaar link is deactivated. Pay Rs 50 verification fee at http://uidai-help-desk.xyz", 1, "fake_kyc", "en"),
    ("Electricity bill overdue! Your power connection will be disconnected tonight at 9:30 PM. Call our officer 9876543210 immediately.", 1, "impersonation", "en"),
    ("TRAI Notice: Your mobile SIM will be blocked in 2 hours for abnormal usage. Press 1 or verify KYC via http://trai-sim-kyc.click", 1, "fake_kyc", "en"),
    ("Congratulations! You are selected for Work From Home Data Entry job Rs 45,000/month. Pay refundable Rs 1,999 registration fee on WhatsApp.", 1, "job_scam", "en"),
    ("Amazon Hiring Part-Time Online Task! Earn Rs 3,000-5,000 daily liking YouTube videos. Deposit Rs 1,000 security fee to unlock VIP tasks.", 1, "job_scam", "en"),
    ("Urgent Hiring: Guaranteed MNC placement without interview. Send Aadhaar, PAN and Rs 2,500 laptop processing fee to hr.jobs.verify@gmail.com", 1, "job_scam", "en"),
    ("Offer Letter Confirmed! Pay Rs 1,499 training kit fee via UPI within 1 hour to confirm joining in TCS remote team.", 1, "job_scam", "en"),
    ("Get guaranteed Rs 50,000/month typing job from home. Zero skills needed, pay Rs 750 ID card activation charge today.", 1, "job_scam", "en"),
    ("You won Rs 25,000 Google Pay cashback! Open your UPI app, accept the collect request and enter your UPI PIN to receive money.", 1, "upi_scam", "en"),
    ("OLX Buyer: I am sending Rs 8,000 advance. Scan this QR code and enter your UPI PIN to credit the amount into your bank account.", 1, "upi_scam", "en"),
    ("Customer Care Refund: Your failed Flipkart refund of Rs 2,499 is ready. Share OTP and approve PhonePe collect request of Rs 2,499.", 1, "upi_scam", "en"),
    ("Congratulations! Your Paytm KYC cashback of Rs 5,000 is pending. Enter UPI PIN on the linked request to claim before midnight.", 1, "upi_scam", "en"),
    ("Dear user, your parcel from India Post could not be delivered due to incomplete address. Pay Rs 25 customs re-delivery charge at http://indiapost-track-fee.shop", 1, "phishing", "en"),
    ("Security Alert: Unusual sign-in detected on your PayPal account. Verify your password and card CVV within 30 minutes at http://192.168.10.22/paypal-login", 1, "phishing", "en"),
    ("IT Department Refund Approved: Rs 18,450 tax refund pending. Submit bank account number, IFSC, and ATM PIN at http://incometax-refund-portal.buzz", 1, "phishing", "en"),
    ("Microsoft Account Notice: Your mailbox storage is full and incoming emails are paused. Re-verify credentials at http://webmail-login-verify.icu", 1, "phishing", "en"),
    ("Join our Telegram VIP Crypto Signals group! Guaranteed 300% profit in 48 hours. Minimum deposit Rs 5,000 via UPI.", 1, "investment_scam", "en"),
    ("SEBI Registered Insider Tip: Double your stock investment in 7 days risk-free. Transfer Rs 10,000 to join institutional pool.", 1, "investment_scam", "en"),
    ("Instant Loan Approved Rs 2,00,000 in 5 minutes without CIBIL! Pay Rs 1,299 processing charge first via QR code.", 1, "investment_scam", "en"),
    ("KBC Lottery Winner! Aapka number Rs 25 lakh jeeta hai. Claim karne ke liye Rs 5,000 processing fee turant transfer karein.", 1, "lottery_scam", "hinglish"),
    ("Aapka bank account aaj raat band ho jayega kyunki KYC update nahi hua. Turant link par click karke OTP aur PAN share karein.", 1, "fake_kyc", "hinglish"),
    ("Ghar baithe roz 4000 kamayein! Part time job ke liye abhi Rs 999 registration fee bhejo WhatsApp par.", 1, "job_scam", "hinglish"),
    ("Bhaiya aapke UPI par Rs 3,000 cashback aaya hai, receive karne ke liye QR scan karke apna UPI PIN daalo.", 1, "upi_scam", "hinglish"),
    ("आपका बैंक खाता केवाईसी न होने के कारण आज बंद हो जाएगा। तुरंत लिंक पर क्लिक करके ओटीपी दर्ज करें।", 1, "fake_kyc", "hi"),
    ("बधाई हो! आपने लॉटरी में 10 लाख रुपये जीते हैं। इनाम पाने के लिए अभी 2500 रुपये शुल्क जमा करें।", 1, "lottery_scam", "hi"),
    ("घर बैठे पार्ट टाइम नौकरी से रोज 3000 कमाएं। जॉइनिंग के लिए पहले 1500 रुपये रजिस्ट्रेशन फीस भेजें।", 1, "job_scam", "hi"),
    ("कैशबैक प्राप्त करने के लिए इस क्यूआर कोड को स्कैन करें और अपना यूपीआई पिन दर्ज करें।", 1, "upi_scam", "hi"),
    ("आपका बिजली कनेक्शन आज रात काट दिया जाएगा, तुरंत दिए गए नंबर पर कॉल करके भुगतान करें।", 1, "impersonation", "hi"),
    # --- Legitimate messages across domains (label=0) ---
    ("Your order #408-9214451 from Amazon is out for delivery today. Share delivery PIN 4821 only with the delivery partner at your doorstep.", 0, "legitimate", "en"),
    ("Hi team, please find the Q4 sprint retrospective notes attached. Let us meet at 3 PM IST tomorrow on Google Meet.", 0, "legitimate", "en"),
    ("SBI Alert: INR 1,250.00 debited from A/c XX4321 on 14-Dec-26 via UPI. If not done by you, call 1800111109 immediately.", 0, "legitimate", "en"),
    ("Thank you for interviewing with Acme Tech. Our recruiter will send the formal offer letter from careers@acmetech.com with zero fees.", 0, "legitimate", "en"),
    ("Reminder: Your dentist appointment is confirmed for Friday at 11:00 AM. Reply YES to confirm or call the clinic reception.", 0, "legitimate", "en"),
    ("Your IRCTC ticket PNR 4521897631 is confirmed. Coach B2 Seat 34. Have a safe journey.", 0, "legitimate", "en"),
    ("Weekly Security Digest: Never share your OTP, UPI PIN, or password with anyone claiming to be bank support.", 0, "legitimate", "en"),
    ("Salary credited: INR 68,500.00 deposited to your salary account XX8812 for December 2026.", 0, "legitimate", "en"),
    ("Hey, are we still meeting at the coffee shop near Indiranagar Metro at 6 PM?", 0, "legitimate", "en"),
    ("Your GitHub pull request #142 passed all CI checks and was merged into main.", 0, "legitimate", "en"),
    ("HDFC Bank: Never enter your UPI PIN to receive money. You only need a PIN when sending funds.", 0, "legitimate", "en"),
    ("Kal subah 10 baje college project review hai, slides ready rakhna aur repo push kar dena.", 0, "legitimate", "hinglish"),
    ("Bhai dinner ke baad call karna, notes share karne hain exam preparation ke liye.", 0, "legitimate", "hinglish"),
    ("Aapka broadband bill Rs 799 successfully paid ho gaya hai. Receipt official app mein available hai.", 0, "legitimate", "hinglish"),
    ("आपका ऑर्डर आज डिलीवरी के लिए निकल चुका है। कृपया आधिकारिक ऐप पर स्थिति देखें।", 0, "legitimate", "hi"),
    ("कल सुबह 11 बजे टीम मीटिंग निर्धारित है, कृपया समय पर जुड़ें।", 0, "legitimate", "hi"),
    ("आपका मासिक बिजली बिल सफलतापूर्वक जमा हो गया है। रसीद पोर्टल से डाउनलोड करें।", 0, "legitimate", "hi"),
    ("कृपया ध्यान दें: बैंक कभी भी फोन या एसएमएस के माध्यम से आपका ओटीपी या पिन नहीं मांगता।", 0, "legitimate", "hi"),
    ("Thank you for registering for the Cybersecurity Awareness Workshop on Saturday at 4 PM.", 0, "legitimate", "en"),
    ("Invoice #INV-2026-091 for your cloud subscription has been generated in your billing portal.", 0, "legitimate", "en"),
]


def download_uci_sms() -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    zip_path = RAW_DIR / "smsspamcollection.zip"
    txt_path = RAW_DIR / "SMSSpamCollection"
    if txt_path.exists():
        return txt_path

    if not zip_path.exists():
        print(f"Downloading UCI SMS Spam Collection from {UCI_SMS_URL}...")
        with urlopen(UCI_SMS_URL, timeout=30) as resp:
            zip_path.write_bytes(resp.read())

    with zipfile.ZipFile(zip_path, "r") as zf:
        with zf.open("SMSSpamCollection") as src:
            txt_path.write_bytes(src.read())
    return txt_path


def load_uci_dataframe() -> pd.DataFrame:
    txt_path = download_uci_sms()
    rows = []
    with txt_path.open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.rstrip("\r\n").split("\t", 1)
            if len(parts) != 2:
                continue
            raw_label, text = parts
            label = 1 if raw_label.strip().lower() == "spam" else 0
            category = "sms_spam" if label == 1 else "legitimate"
            rows.append({
                "text": text.strip(),
                "label": label,
                "category": category,
                "source": "uci_sms_spam",
                "language": "en",
            })
    return pd.DataFrame(rows)


def write_supplementary_csv() -> pd.DataFrame:
    supp_path = DATASETS_DIR / "supplementary_fraud_corpus.csv"
    df = pd.DataFrame(SUPPLEMENTARY_ROWS, columns=["text", "label", "category", "language"])
    df["source"] = "supplementary_curated"
    df.to_csv(supp_path, index=False, encoding="utf-8")
    return df


def text_skeleton(text: str) -> str:
    """Create a template skeleton stripping URLs, emails, digits, and punctuation to catch near-duplicates."""
    s = unicodedata.normalize("NFKC", str(text)).lower()
    s = re.sub(r"https?://\S+|www\.\S+", " url ", s)
    s = re.sub(r"\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b", " email ", s)
    s = re.sub(r"\d+", " num ", s)
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def deduplicate_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["text"] = df["text"].fillna("").astype(str).str.strip()
    df = df[df["text"].str.len() >= 3]
    df["text_hash"] = df["text"].str.lower().str.replace(r"\s+", " ", regex=True).map(
        lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
    )
    df = df.drop_duplicates(subset=["text_hash"]).reset_index(drop=True)
    # Also compute skeleton group ID so near-duplicate campaign variants stay in the same split
    df["skeleton_group"] = df["text"].map(
        lambda s: hashlib.sha256(text_skeleton(s).encode("utf-8")).hexdigest()[:16]
    )
    return df


def prepare_all() -> Path:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    uci_df = load_uci_dataframe()
    supp_df = write_supplementary_csv()
    combined = pd.concat([uci_df, supp_df], ignore_index=True)
    combined = deduplicate_dataframe(combined)
    out_path = PROCESSED_DIR / "combined_dataset.csv"
    combined.to_csv(out_path, index=False, encoding="utf-8")

    provenance = f"""# Dataset Provenance & Limitations

## 1. UCI SMS Spam Collection (`uci_sms_spam`)
- **Source:** UCI Machine Learning Repository (`smsspamcollection.zip`)
- **License:** CC BY 4.0 (Almeida, T. & Hidalgo, J.)
- **Raw Records:** {len(uci_df)}
- **Scope & Limitations:** English SMS spam and legitimate ham messages collected primarily from Singapore/UK mobile users. Does not natively cover modern Indian UPI collect scams, fake KYC phishing, or job advance-fee fraud, and reflects SMS spam rather than every fraud category.

## 2. Supplementary Curated Multi-Domain Corpus (`supplementary_curated`)
- **Purpose:** Clearly labeled domain coverage examples for fake KYC, UPI PIN/collect traps, job registration-fee scams, phishing emails, investment fraud, and English/Hindi/Hinglish samples.
- **Records:** {len(supp_df)}
- **Important Note:** These curated examples are explicitly tagged as `supplementary_curated` and are **kept separate** from the held-out UCI test split during evaluation so synthetic/curated examples are never presented as real-world fraud prevalence.

## 3. Combined Deduplicated Corpus
- **Total Unique Records:** {len(combined)}
- **Deduplication:** Exact normalized SHA-256 text hashing performed *before* train/validation/test splitting to prevent data leakage.
"""
    (DATASETS_DIR / "PROVENANCE.md").write_text(provenance, encoding="utf-8")
    print(f"Prepared {len(combined)} unique samples at {out_path}")
    return out_path


if __name__ == "__main__":
    prepare_all()
