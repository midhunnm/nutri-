# 🥗 NutriBot – AI-Powered Nutrition Agent

> **IBM Watsonx.ai + Granite** · **Python Flask** · **Bootstrap 5** · **Dark Mode** · **Mobile-ready**

An intelligent nutrition assistant that provides personalised meal plans, calorie analysis, BMI calculations, family diet planning, and Indian food recommendations — all powered by IBM's Granite large language model.

---

## ✨ Features

| Feature | Description |
|---|---|
| 💬 **AI Chat** | Conversational interface powered by `ibm/granite-13b-instruct-v2` |
| 🥗 **Meal Planner** | Generate 1–14 day personalised meal plans |
| 📊 **Nutrition Dashboard** | Macros, daily targets, meal timing overview |
| 🏋️ **BMI & TDEE Calculator** | Harris-Benedict formula + activity multiplier |
| 👨‍👩‍👧 **Family Plan** | Individual plans for every family member |
| 🔍 **Food Analyser** | Detailed nutrition breakdown of any meal |
| 👤 **Profile System** | Persistent user profile for personalisation |
| 🌙 **Dark Mode** | Saved preference, toggle anytime |
| 📱 **Mobile Responsive** | Full Bootstrap 5 responsive layout |

---

## 🗂️ Project Structure

```
nutrition-agent/
├── app.py                  ← Flask backend + AGENT_INSTRUCTIONS
├── requirements.txt
├── .env.example            ← Copy to .env and fill credentials
├── templates/
│   └── index.html          ← Full SPA template (7 tabs)
└── static/
    ├── style.css           ← Custom design system (light + dark)
    ├── app.js              ← All frontend logic
    └── favicon.svg
```

---

## 🚀 Quick Start

### 1 · Prerequisites

- Python 3.9+
- An [IBM Cloud account](https://cloud.ibm.com/registration)
- A [Watsonx.ai project](https://dataplatform.cloud.ibm.com/)

### 2 · Get IBM Credentials

1. Log in to [IBM Cloud](https://cloud.ibm.com)
2. Go to **Manage → Access (IAM) → API keys** → Create a new API key → copy it
3. Open [Watsonx.ai](https://dataplatform.cloud.ibm.com/) → select your project → copy the **Project ID** from *Manage → General*

### 3 · Setup

```bash
# Clone / navigate into the project folder
cd nutrition-agent

# Create and activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure credentials
cp .env.example .env
# Open .env in any editor and fill in:
#   IBM_API_KEY=<your-ibm-cloud-api-key>
#   WATSONX_PROJECT_ID=<your-watsonx-project-id>
```

### 4 · Run

```bash
python app.py
```

Open your browser: **http://localhost:5000**

---

## ⚙️ Customising the Agent

All agent behaviour is controlled by the `AGENT_INSTRUCTIONS` dictionary at the **top of `app.py`**. No prompt engineering needed — just edit the values:

```python
AGENT_INSTRUCTIONS = {
    # Identity
    "agent_name": "NutriBot",
    "tone": "friendly, warm, and encouraging",

    # Diet specialisation
    "default_diet_type": "vegetarian",      # change to "keto", "vegan", etc.
    "cuisine_preferences": ["Indian", "Mediterranean"],

    # Indian staples included in suggestions
    "indian_staples": ["dal", "roti", "idli", ...],

    # Safety guardrails
    "safety_rules": [
        "Never prescribe medicines by brand name.",
        ...
    ],

    # Response style
    "response_format": {
        "use_emojis": True,
        "include_calorie_counts": True,
        "max_response_length": "medium",    # short / medium / long
    },
    ...
}
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Main web application |
| `POST` | `/api/chat` | Chat with the AI agent |
| `POST` | `/api/bmi` | Calculate BMI + TDEE |
| `POST` | `/api/meal-plan` | Generate AI meal plan |
| `POST` | `/api/family-plan` | Generate family nutrition plan |
| `POST` | `/api/analyze` | Analyse food nutrition |
| `GET/POST` | `/api/profile` | Get / set user profile |
| `POST` | `/api/clear` | Clear session/chat history |
| `GET` | `/api/health` | Health check |

### Example: Chat API

```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Give me a 7-day Indian meal plan for weight loss"}'
```

### Example: BMI API

```bash
curl -X POST http://localhost:5000/api/bmi \
  -H "Content-Type: application/json" \
  -d '{"weight": 75, "height": 170, "age": 30, "gender": "male", "activity": "moderate"}'
```

---

## 🐳 Docker Deployment

```dockerfile
# Dockerfile (create in project root)
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
```

```bash
docker build -t nutribot .
docker run -p 5000:5000 --env-file .env nutribot
```

---

## ☁️ IBM Cloud Code Engine Deployment

```bash
# Install IBM Cloud CLI + Code Engine plugin
ibmcloud login
ibmcloud ce project create --name nutribot-project
ibmcloud ce project select --name nutribot-project

# Create secrets from .env
ibmcloud ce secret create --name nutribot-secrets \
  --from-env-file .env

# Deploy
ibmcloud ce application create \
  --name nutribot \
  --image icr.io/<your-namespace>/nutribot:latest \
  --env-from-secret nutribot-secrets \
  --port 5000
```

---

## 🌐 Environment Variables Reference

| Variable | Required | Description |
|---|---|---|
| `IBM_API_KEY` | ✅ | IBM Cloud API Key |
| `WATSONX_PROJECT_ID` | ✅ | Watsonx.ai Project ID |
| `WATSONX_URL` | ✅ | Watsonx endpoint URL (default: `us-south`) |
| `FLASK_SECRET_KEY` | ✅ | Flask session secret (set a random string) |
| `FLASK_ENV` | ☑️ | `development` or `production` |
| `FLASK_PORT` | ☑️ | Port number (default: `5000`) |

---

## 🔐 Security Notes

- `.env` is in `.gitignore` — **never commit credentials**
- The API key is loaded exclusively via `python-dotenv` — never hard-coded
- Session data is server-side; no sensitive data goes to the browser
- Set a strong `FLASK_SECRET_KEY` in production

---

## 📦 Dependencies

| Package | Version | Purpose |
|---|---|---|
| `flask` | 3.0.3 | Web framework |
| `flask-cors` | 4.0.1 | Cross-origin requests |
| `python-dotenv` | 1.0.1 | Env file loading |
| `ibm-watsonx-ai` | 1.1.2 | Watsonx.ai SDK + Granite |
| `gunicorn` | 22.0.0 | Production WSGI server |

---

## 🤝 Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit: `git commit -m 'Add my feature'`
4. Push: `git push origin feature/my-feature`
5. Open a Pull Request

---

## 📄 License

MIT License — feel free to use, modify, and distribute.

---

> **Disclaimer:** NutriBot is an AI assistant. Always consult a qualified nutritionist or doctor before making significant dietary changes, especially if you have a medical condition.
