# 🏠 Real Estate AI Platform — Railway Deployment

Production-grade FastAPI backend deployed on Railway.app.
**Hyderabad · Bangalore · Tirupati**

---

## 🚀 Deploy to Railway in 10 Minutes

### Step 1 — GitHub (one time)

```bash
# In Git Bash on your Windows machine:
cd D:/
unzip real-estate-ai-railway.zip
cd reai-prod

git init
git add .
git commit -m "Real Estate AI Platform v2"
git branch -M main

# Create empty repo on github.com first, then:
git remote add origin https://github.com/YOUR_USERNAME/real-estate-ai.git
git push -u origin main
```

### Step 2 — Railway Setup

1. Go to **https://railway.app** → Sign up free with GitHub
2. Click **"New Project"** → **"Deploy from GitHub repo"**
3. Select your `real-estate-ai` repository
4. Railway auto-detects the `Dockerfile` — click **Deploy**

### Step 3 — Add PostgreSQL

1. In your Railway project → Click **"+ Add Service"**
2. Choose **"Database"** → **"PostgreSQL"**
3. Railway automatically adds `DATABASE_URL` to your env vars ✅

### Step 4 — Set Environment Variables

In Railway project → **Variables** tab, click **"+ New Variable"** for each:

| Variable | Value |
|---|---|
| `SECRET_KEY` | Run: `python3 -c "import secrets; print(secrets.token_hex(32))"` |
| `ADMIN_EMAIL` | `admin@reai.in` |
| `ADMIN_PASSWORD` | Choose a strong password |
| `ENVIRONMENT` | `production` |
| `OPENAI_API_KEY` | Your OpenAI key (optional — enables AI analysis) |

### Step 5 — Get Your Live URL

After deploy (~3 min build time):
- Railway gives you: `https://real-estate-ai-production.up.railway.app`
- Click **"Generate Domain"** if not auto-assigned

### Step 6 — Seed the Database (one time)

```bash
# 1. Login to get token
curl -X POST https://YOUR-APP.up.railway.app/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@reai.in","password":"YOUR_PASSWORD"}'

# Copy the access_token from the response

# 2. Seed 400 properties
curl https://YOUR-APP.up.railway.app/api/v1/properties/seed \
  -H "Authorization: Bearer YOUR_TOKEN"

# Response: {"message": "Seeded 400 properties.", "seeded": true}
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register user |
| POST | `/api/v1/auth/login` | Login → JWT token |
| GET  | `/api/v1/auth/me` | Current user |
| GET  | `/api/v1/properties` | List properties (paginated + filters) |
| GET  | `/api/v1/properties/seed` | Seed 400 properties (first run) |
| POST | `/api/v1/properties` | Create listing (Agent/Admin) |
| GET  | `/api/v1/dashboard` | City + area market stats |
| POST | `/api/v1/ai/predict-price` | XGBoost fair price estimate |
| POST | `/api/v1/ai/recommend` | Property recommendations |
| POST | `/api/v1/ai/emi` | EMI calculator |
| GET  | `/api/v1/ai/hot-areas?city=Hyderabad` | Hot area ranking |
| POST | `/api/v1/ai/verdict` | AI bull/bear investment verdict |
| POST | `/api/v1/ai/generate-agreement` | Revenue agreement generator |

**Interactive Docs:** `https://YOUR-APP.up.railway.app/api/docs`

---

## 🧪 Test the API

```bash
BASE=https://YOUR-APP.up.railway.app

# Login
TOKEN=$(curl -s -X POST $BASE/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@reai.in","password":"YOUR_PASSWORD"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# List properties
curl "$BASE/api/v1/properties?city=Hyderabad&page=1&page_size=5" \
  -H "Authorization: Bearer $TOKEN"

# Fair price estimate
curl -X POST $BASE/api/v1/ai/predict-price \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"city":"Hyderabad","area":"Gachibowli","sqft":1400,"property_type":"apartment","bedrooms":3,"has_parking":true}'

# Hot areas
curl "$BASE/api/v1/ai/hot-areas?city=Hyderabad&limit=10" \
  -H "Authorization: Bearer $TOKEN"

# AI verdict
curl -X POST $BASE/api/v1/ai/verdict \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"city":"Hyderabad","area":"Gachibowli","property_type":"Apartment","price":9500000,"rent_monthly":32000,"sqft":1400,"bedrooms":3,"age_years":3,"has_parking":true,"rental_yield_pct":4.0,"invest_score":0.72}'
```

---

## 💡 Free Tier Notes

Railway free tier gives **$5/month credit** which covers:
- 1 FastAPI service (~$2–3/month)
- 1 PostgreSQL database (~$1–2/month)

**Total: runs free on hobby projects with the $5 credit.**

To stay free:
- Set **sleep on idle** in Railway settings
- Use Railway's starter plan ($0 with credit card)

---

## Project Structure

```
reai-prod/
├── Dockerfile          ← Single container, Railway-optimized
├── railway.toml        ← Railway deployment config
├── backend/
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── core/       ← config, security, cache, logging
│       ├── db/         ← session, seed
│       ├── models/     ← User, Property (SQLAlchemy)
│       ├── schemas/    ← Pydantic request/response models
│       ├── api/v1/     ← all endpoints
│       ├── services/   ← ML service client
│       └── ml/         ← local predictor fallback
└── modules/
    ├── config/         ← city areas, pricing benchmarks
    ├── data/           ← property_data, hot_areas, agreements
    ├── features/       ← feature engineering
    ├── models/         ← XGBoost price model
    ├── llm/            ← verdict, analyzer
    ├── decision/       ← BUY/WATCH/PASS engine
    └── utils/          ← helpers, logger
```
