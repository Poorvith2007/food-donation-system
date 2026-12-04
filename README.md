# 🍱 Food Donation & Distribution Management System

**SDG 2 – Zero Hunger** | DevOps Mini Project

A Flask + MySQL web application that connects food donors with recipients/NGOs,
backed by a complete DevOps pipeline: **GitHub → GitHub Actions → Docker → Render**.

---

## 🚀 Features
- Donor registration
- Add surplus food donations
- Recipient browsing & request
- Admin approval & distribution tracking

## 🧰 Tech Stack
- Python Flask, MySQL, HTML/CSS
- Docker + Docker Compose
- GitHub Actions (CI)
- Render (deployment)

## 📦 Run Locally (without Docker)
```bash
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 1. Create DB
mysql -u root -p < database/schema.sql

# 2. Run
python app.py