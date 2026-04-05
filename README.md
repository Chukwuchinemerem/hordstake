# 🚀 Hordstake – AI-Powered Staking & Investment Platform

A full-stack crypto investment platform built with **Django + HTML + Tailwind CSS + JavaScript**.

---

## ✅ Features

- 🔐 User registration, login, and profile management
- 💰 Deposit system with BTC, ETH, TON, USDT TRC20 wallet addresses (admin-configurable)
- 📈 Investment plans with automatic daily ROI crediting
- 💸 Withdrawal requests with admin approval workflow
- 🎁 Referral system with configurable commission percentage
- 🔔 Real-time notifications for all account events
- 👑 Full admin dashboard to manage users, deposits, withdrawals, plans, wallets, and settings
- 📱 Fully responsive – works on mobile and desktop
- 💬 WhatsApp floating support widget (+1 579-478-4529)
- 🚀 Render.com ready for instant deployment

---

## 🖥️ Local Setup (Development)

### 1. Prerequisites
- Python 3.10+ installed
- pip installed

### 2. Clone / Extract the project
```bash
cd hordstake
```

### 3. Create virtual environment
```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Run database migrations
```bash
python manage.py migrate
```

### 6. Seed default data (plans, wallets, admin user)
```bash
python manage.py seed_data
```
This creates:
- 5 investment plans (Bronze → Black Card)
- 4 crypto wallet slots (BTC, ETH, TON, USDT TRC20)
- Admin user: **username: admin / password: Admin@12345**

### 7. Start the development server
```bash
python manage.py runserver
```

Visit: **http://127.0.0.1:8000**

### 8. Access admin panel
- User dashboard: http://127.0.0.1:8000/dashboard/
- Admin panel:    http://127.0.0.1:8000/admin-panel/

---

## 🌐 Deploy to Render.com (Free/Paid)

### Step 1 – Push to GitHub
```bash
git init
git add .
git commit -m "Initial Hordstake commit"
git remote add origin https://github.com/YOUR_USERNAME/hordstake.git
git push -u origin main
```

### Step 2 – Create a Render Web Service
1. Go to https://render.com and sign in
2. Click **New → Web Service**
3. Connect your GitHub repo
4. Render auto-detects `render.yaml` – click **Apply**

### Step 3 – Set Environment Variables on Render
In your Render dashboard → Environment:

| Key | Value |
|-----|-------|
| `SECRET_KEY` | A long random string (generate at https://djecrety.ir/) |
| `DEBUG` | `False` |
| `DATABASE_URL` | (auto-set if you add a Render PostgreSQL database) |

### Step 4 – Add a PostgreSQL Database (recommended)
1. In Render dashboard: **New → PostgreSQL**
2. After creation, copy the **Internal Database URL**
3. Add it as `DATABASE_URL` in your web service environment variables

### Step 5 – Run seed command after first deploy
In Render dashboard → your web service → **Shell**:
```bash
python manage.py seed_data
```

### Step 6 – Your site is live! 🎉
Visit your Render URL (e.g. https://hordstake.onrender.com)

---

## ⚙️ Admin Panel Guide

| URL | Purpose |
|-----|---------|
| `/admin-panel/` | Dashboard overview |
| `/admin-panel/users/` | View and manage all users |
| `/admin-panel/deposits/` | Confirm or reject deposits |
| `/admin-panel/withdrawals/` | Approve or reject withdrawals |
| `/admin-panel/plans/` | Create/edit investment plans |
| `/admin-panel/wallets/` | Set BTC/ETH/TON/USDT wallet addresses |
| `/admin-panel/settings/` | Site name, ROI rules, referral % |
| `/admin-panel/run-roi/` | Manually credit daily ROI to all active investments |

### ⚡ Daily ROI Automation
ROI is credited by clicking **"Run ROI Now"** in the admin sidebar. For production, set up a cron job or Render Cron Job:
- Command: `python manage.py shell -c "from core.utils import credit_roi_for_all; credit_roi_for_all()"`
- Schedule: `0 0 * * *` (midnight daily)

---

## 🔑 Default Admin Credentials
```
Username: admin
Password: Admin@12345
```
⚠️ **CHANGE THIS IMMEDIATELY** after first login via `/django-admin/`

---

## 📁 Project Structure
```
hordstake/
├── hordstake/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── core/               # Main application
│   ├── models.py       # Database models
│   ├── views.py        # User-facing views
│   ├── admin_views.py  # Admin panel views
│   ├── urls.py         # URL routing
│   ├── utils.py        # ROI engine + helpers
│   └── management/
│       └── commands/
│           └── seed_data.py
├── templates/
│   ├── base.html           # Global layout
│   ├── core/               # Public pages
│   ├── dashboard/          # User dashboard
│   ├── admin_panel/        # Admin panel
│   └── registration/       # Login / Register
├── static/             # CSS, JS, images
├── media/              # User uploads
├── requirements.txt
├── Procfile
├── render.yaml
└── manage.py
```

---

## 🛠️ Customization

- **Change WhatsApp number**: Search for `15794784529` in `templates/base.html` and replace
- **Change site colors**: Edit CSS variables in `templates/base.html` (`:root { --red, --navy }`)
- **Add new coin**: Admin Panel → Wallets → add coin in `admin_views.py` coin_config list
- **Change referral %**: Admin Panel → Settings → Referral Bonus %

---

Built with ❤️ using Django, Tailwind CSS, and vanilla JavaScript.
