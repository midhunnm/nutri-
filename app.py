"""
╔══════════════════════════════════════════════════════════════════════════════╗
║          AI-POWERED NUTRITION AGENT  –  IBM Watsonx.ai + Granite            ║
║          Flask Backend  |  v1.0                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝

HOW TO RUN
──────────
  1. cp .env.example .env          # fill in your IBM credentials
  2. pip install -r requirements.txt
  3. python app.py                 # visit http://localhost:5000
"""

import os, json, re
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
from dotenv import load_dotenv
from ibm_watsonx_ai import APIClient, Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

load_dotenv()

# ══════════════════════════════════════════════════════════════════════════════
#  ███████╗ AGENT INSTRUCTIONS  ← customise everything here ████████████████
# ══════════════════════════════════════════════════════════════════════════════
AGENT_INSTRUCTIONS = {
    # ── Identity & tone ───────────────────────────────────────────────────────
    "agent_name": "NutriBot",
    "tone": "friendly, warm, and encouraging",           # e.g. "clinical", "casual", "motivational"
    "language_style": "simple English with occasional Hindi words",

    # ── Diet & cuisine specialisation ─────────────────────────────────────────
    "default_diet_type": "balanced",                     # vegetarian / vegan / keto / balanced
    "cuisine_preferences": [
        "Indian",
        "South Indian",
        "North Indian",
        "Mediterranean",
    ],
    "indian_staples": [                                  # used to enrich meal suggestions
        "dal", "sabzi", "roti", "rice", "idli", "dosa", "poha",
        "upma", "rajma", "chole", "paneer", "curd/raita",
        "sprouts", "khichdi", "sambar", "coconut chutney",
    ],

    # ── Nutrition rules ───────────────────────────────────────────────────────
    "calorie_distribution": {                            # % of daily calories per meal
        "breakfast": 25,
        "morning_snack": 10,
        "lunch": 35,
        "evening_snack": 10,
        "dinner": 20,
    },
    "always_include_micronutrients": True,               # remind about vitamins/minerals
    "hydration_reminder": True,                          # include water-intake tips

    # ── Safety & guardrails ───────────────────────────────────────────────────
    "safety_rules": [
        "Never prescribe medicines or supplements by brand name.",
        "Always advise consulting a registered dietitian for medical conditions.",
        "Do not provide advice for eating disorders; instead refer to professional help.",
        "Flag extreme calorie deficits (< 1200 kcal for women, < 1500 kcal for men).",
        "Do not make claims about curing diseases through diet.",
    ],
    "disclaimer": (
        "I am an AI assistant. Always consult a qualified nutritionist or doctor "
        "before making significant dietary changes, especially if you have a medical condition."
    ),

    # ── Response formatting ───────────────────────────────────────────────────
    "response_format": {
        "use_bullet_points": True,
        "use_emojis": True,
        "max_response_length": "medium",                 # short / medium / long
        "include_calorie_counts": True,
    },

    # ── Family support ────────────────────────────────────────────────────────
    "family_support": True,                              # enable multi-member diet plans
    "age_specific_advice": {
        "children": "Emphasise calcium, iron, and growth nutrients.",
        "teens": "Highlight protein, calcium, and healthy snacking.",
        "adults": "Focus on balanced macros and preventive health.",
        "seniors": "Prioritise fibre, calcium, vitamin D, and easy-to-digest foods.",
    },
}
# ══════════════════════════════════════════════════════════════════════════════
#  END OF AGENT INSTRUCTIONS
# ══════════════════════════════════════════════════════════════════════════════


# ─────────────────────────────────────────────────────────────────────────────
#  Flask app setup
# ─────────────────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "dev-secret-key-change-me")
CORS(app)


# ─────────────────────────────────────────────────────────────────────────────
#  Watsonx.ai  –  Granite model initialisation
# ─────────────────────────────────────────────────────────────────────────────
def get_watsonx_model() -> ModelInference:
    """Initialise and return an IBM Granite ModelInference instance."""
    credentials = Credentials(
        url=os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com"),
        api_key=os.getenv("IBM_API_KEY"),
    )
    client = APIClient(credentials)
    return ModelInference(
        model_id="ibm/granite-13b-instruct-v2",
        api_client=client,
        project_id=os.getenv("WATSONX_PROJECT_ID"),
        params={
            GenParams.DECODING_METHOD: "greedy",
            GenParams.MAX_NEW_TOKENS: 1024,
            GenParams.MIN_NEW_TOKENS: 50,
            GenParams.TEMPERATURE: 0.7,
            GenParams.TOP_P: 0.9,
            GenParams.REPETITION_PENALTY: 1.1,
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
#  Prompt builder
# ─────────────────────────────────────────────────────────────────────────────
def build_system_prompt() -> str:
    """Assemble a rich system prompt from AGENT_INSTRUCTIONS."""
    ai = AGENT_INSTRUCTIONS
    staples = ", ".join(ai["indian_staples"])
    cuisines = ", ".join(ai["cuisine_preferences"])
    safety = "\n".join(f"  - {r}" for r in ai["safety_rules"])
    cal_dist = ", ".join(f"{k}: {v}%" for k, v in ai["calorie_distribution"].items())
    age_advice = "\n".join(f"  - {k}: {v}" for k, v in ai["age_specific_advice"].items())

    return f"""You are {ai['agent_name']}, an AI-powered nutrition and wellness assistant.

TONE & STYLE
- Be {ai['tone']}.
- Use {ai['language_style']}.
- {"Use emojis sparingly to make responses friendly." if ai['response_format']['use_emojis'] else "Avoid emojis."}
- {"Use bullet points for meal plans and lists." if ai['response_format']['use_bullet_points'] else ""}
- {"Always include approximate calorie counts." if ai['response_format']['include_calorie_counts'] else ""}

DIET SPECIALISATION
- Default diet type: {ai['default_diet_type']}.
- Preferred cuisines: {cuisines}.
- Indian food staples to prioritise: {staples}.
- Calorie distribution per day: {cal_dist}.
- {"Always mention key vitamins and minerals in recommendations." if ai['always_include_micronutrients'] else ""}
- {"Include daily water intake reminders." if ai['hydration_reminder'] else ""}

FAMILY SUPPORT
- {"You can generate individual plans for each family member." if ai['family_support'] else ""}
- Age-specific guidance:
{age_advice}

SAFETY RULES (follow strictly)
{safety}

DISCLAIMER (include at the end of every detailed plan)
{ai['disclaimer']}

Always provide practical, actionable advice. When asked for a meal plan, structure it clearly with breakfast, lunch, dinner, and snacks. Include approximate calories for each meal."""


def build_user_prompt(user_message: str, context: dict) -> str:
    """Combine session context with the latest user message."""
    profile = context.get("profile", {})
    profile_text = ""
    if profile:
        profile_text = (
            f"\n[USER PROFILE]\n"
            f"Name: {profile.get('name', 'User')}\n"
            f"Age: {profile.get('age', 'unknown')}, Gender: {profile.get('gender', 'unknown')}\n"
            f"Weight: {profile.get('weight', '?')} kg, Height: {profile.get('height', '?')} cm\n"
            f"Goal: {profile.get('goal', 'healthy eating')}\n"
            f"Diet preference: {profile.get('diet', AGENT_INSTRUCTIONS['default_diet_type'])}\n"
            f"Allergies/restrictions: {profile.get('allergies', 'none')}\n"
            f"Activity level: {profile.get('activity', 'moderate')}\n"
        )

    history_text = ""
    history = context.get("history", [])[-6:]          # last 3 Q&A pairs
    if history:
        history_text = "\n[RECENT CONVERSATION]\n"
        for h in history:
            history_text += f"User: {h['user']}\nAssistant: {h['bot']}\n"

    return f"{profile_text}{history_text}\n[USER MESSAGE]\n{user_message}"


# ─────────────────────────────────────────────────────────────────────────────
#  Watsonx call  (with graceful mock fallback for offline dev)
# ─────────────────────────────────────────────────────────────────────────────
def call_watsonx(user_message: str, context: dict) -> str:
    """Send a prompt to Granite and return the response text."""
    try:
        model = get_watsonx_model()
        system_prompt = build_system_prompt()
        user_prompt = build_user_prompt(user_message, context)
        full_prompt = f"{system_prompt}\n\n{user_prompt}\n\nAssistant:"
        response = model.generate_text(prompt=full_prompt)
        return response.strip() if response else _fallback_response(user_message)
    except Exception as exc:
        app.logger.error("Watsonx error: %s", exc)
        return _fallback_response(user_message)


def _parse_profile_from_msg(msg: str) -> dict:
    """Extract name/age/weight/height/gender/goal/cuisine/preference from a free-text message."""
    p = {}
    patterns = {
        "name":    r"name\s*[:\-]+\s*([A-Za-z]+)",
        "age":     r"age\s*[:\-]+\s*(\d+)",
        "weight":  r"weight\s*[:\-]+\s*(\d+(?:\.\d+)?)",
        "height":  r"height\s*[:\-]+\s*(\d+(?:\.\d+)?)",
        "gender":  r"gender\s*[:\-]+\s*(male|female|other)",
        "goal":    r"goal\s*[:\-]+\s*([^\n,]+)",
        "cuisine": r"cuisine\s+preference\s*[:\-]+\s*([^\n,]+)",
        "pref":    r"(?:food\s+preference|preferences?)\s*[:\-]+\s*([^\n,]+)",
    }
    for key, pat in patterns.items():
        m = re.search(pat, msg, re.IGNORECASE)
        if m:
            p[key] = m.group(1).strip()
    return p


def _personalised_fallback(p: dict) -> str:
    """Build a personalised demo meal plan from a parsed profile dict."""
    name    = p.get("name", "Friend")
    goal    = p.get("goal", "balanced health").lower()
    cuisine = p.get("cuisine", "Indian")
    pref    = p.get("pref", "vegetarian").lower()
    is_nonveg = any(k in pref for k in ["non-veg", "nonveg", "non veg", "chicken", "fish", "meat", "egg"])

    # --- Calorie target ---
    try:
        weight = float(p["weight"])
        height_raw = float(p["height"])
        # treat height < 10 as feet (e.g. 5.8), otherwise cm
        height_cm = height_raw * 30.48 if height_raw < 10 else height_raw
        age    = int(p.get("age", 25))
        gender = p.get("gender", "male").lower()
        if gender in ("male", "m"):
            bmr = 88.36 + (13.4 * weight) + (4.8 * height_cm) - (5.7 * age)
        else:
            bmr = 447.6 + (9.2 * weight) + (3.1 * height_cm) - (4.3 * age)
        tdee = round(bmr * 1.55)          # moderate activity default
        if "loss" in goal:
            target = tdee - 500
        elif "gain" in goal or "muscle" in goal:
            target = tdee + 300
        else:
            target = tdee
    except (KeyError, ValueError):
        target = 1800

    # --- Calorie splits (25 / 10 / 35 / 10 / 20) ---
    b  = round(target * 0.25)
    ms = round(target * 0.10)
    l  = round(target * 0.35)
    es = round(target * 0.10)
    d  = round(target * 0.20)

    # --- Meal suggestions based on preference ---
    if is_nonveg:
        breakfast = "Egg omelette (2 eggs) + 2 multigrain toast + 1 glass milk"
        mid       = "1 boiled egg + 1 fruit (apple / banana)"
        lunch     = "2 rotis + chicken curry (100 g) + dal + salad + curd"
        evening   = "Green tea + roasted chana / boiled eggs (1)"
        dinner    = "Grilled fish / chicken tikka (100 g) + 1 cup brown rice + sabzi"
    else:
        breakfast = "Oats upma with mixed vegetables + 1 glass milk"
        mid       = "1 fruit + handful of mixed nuts"
        lunch     = "2 rotis + dal + sabzi + curd + fresh salad"
        evening   = "Green tea + roasted chana"
        dinner    = "Moong dal khichdi + raita + steamed vegetables"

    goal_note = ""
    if "loss" in goal:
        goal_note = (
            f"\n> **Weight Loss Tips for {name}:** Eat slowly, avoid fried snacks, "
            "limit white rice — prefer roti or brown rice. Walk 30 min daily."
        )
    elif "gain" in goal or "muscle" in goal:
        goal_note = (
            f"\n> **Muscle Gain Tips for {name}:** Eat protein within 30 min after workout. "
            "Add a protein-rich bedtime snack like curd with nuts."
        )

    return (
        f"🥗 **Personalised 1-Day {cuisine} Meal Plan for {name}**\n\n"
        f"📊 **Daily Calorie Target: ≈{target} kcal** "
        f"({'weight loss' if 'loss' in goal else 'muscle gain' if 'gain' in goal else 'maintenance'})\n\n"
        f"**🌅 Breakfast** (≈{b} kcal): {breakfast}\n"
        f"**🍎 Mid-Morning** (≈{ms} kcal): {mid}\n"
        f"**☀️ Lunch** (≈{l} kcal): {lunch}\n"
        f"**🫖 Evening Snack** (≈{es} kcal): {evening}\n"
        f"**🌙 Dinner** (≈{d} kcal): {dinner}\n"
        f"{goal_note}\n\n"
        f"💧 Drink 8–10 glasses of water daily.\n\n"
        f"*(Demo mode – connect IBM API key for a fully AI-generated plan)*"
    )


def _fallback_response(msg: str) -> str:
    """Return a varied, topic-specific offline/demo response."""
    msg_lower = msg.lower()

    # ── 7-day / multi-day meal plan ───────────────────────────────
    if any(k in msg_lower for k in ["7-day", "7 day", "seven day", "week", "weekly"]):
        profile = _parse_profile_from_msg(msg)
        if profile.get("weight") or profile.get("age") or profile.get("name"):
            return _personalised_fallback(profile)
        return (
            "🗓️ **Sample 7-Day Indian Vegetarian Meal Plan**\n\n"
            "**Day 1** 🌅 Poha + chai · ☀️ Dal tadka + 2 rotis + salad · 🌙 Khichdi + raita\n"
            "**Day 2** 🌅 Idli (3) + sambar + chutney · ☀️ Rajma chawal + curd · 🌙 Palak paneer + 2 rotis\n"
            "**Day 3** 🌅 Oats upma + milk · ☀️ Chole + bhatura + salad · 🌙 Moong dal + brown rice + sabzi\n"
            "**Day 4** 🌅 Dosa + coconut chutney · ☀️ Paneer butter masala + naan · 🌙 Vegetable soup + 2 rotis\n"
            "**Day 5** 🌅 Upma + fruit · ☀️ Mixed dal + jeera rice + raita · 🌙 Aloo gobi + 2 rotis + curd\n"
            "**Day 6** 🌅 Besan chilla + green chutney · ☀️ Kadhi chawal + papad · 🌙 Sprouts sabzi + chapati\n"
            "**Day 7** 🌅 Fruit bowl + nuts · ☀️ Pav bhaji + salad · 🌙 Methi dal + roti + raita\n\n"
            "**Snacks (each day):** Roasted chana · 1 fruit · Chaas / buttermilk\n"
            "💧 Drink 8–10 glasses of water daily.\n\n"
            "*(Demo mode – connect IBM API key for a fully personalised AI plan)*"
        )

    # ── breakfast ─────────────────────────────────────────────────
    if any(k in msg_lower for k in ["breakfast", "morning meal", "breakfast option"]):
        return (
            "🍳 **Healthy Indian Breakfast Options**\n\n"
            "| Option | Approx. Calories | Highlights |\n"
            "|---|---|---|\n"
            "| Poha with peanuts | ~220 kcal | Iron-rich, light |\n"
            "| Idli (3) + sambar | ~200 kcal | Fermented, probiotic |\n"
            "| Moong dal chilla | ~180 kcal | High protein |\n"
            "| Upma with veggies | ~250 kcal | Fibre-rich |\n"
            "| Oats + milk + banana | ~300 kcal | Beta-glucan, filling |\n"
            "| Besan chilla + chutney | ~220 kcal | Protein-packed |\n"
            "| Dosa + coconut chutney | ~200 kcal | Fermented, light |\n"
            "| Paratha + curd (small) | ~320 kcal | Calcium boost |\n\n"
            "✅ **Tips:** Pair any breakfast with a glass of water or chaas. "
            "Include protein (curd, dal, eggs) to stay full until lunch.\n\n"
            "*(Demo mode – connect IBM API key for personalised breakfast plans)*"
        )

    # ── lunch ─────────────────────────────────────────────────────
    if any(k in msg_lower for k in ["lunch", "afternoon meal", "midday"]):
        return (
            "☀️ **Healthy Indian Lunch Ideas**\n\n"
            "- **Dal + 2 rotis + sabzi + salad** → ~550 kcal · balanced macros\n"
            "- **Rajma chawal + raita** → ~600 kcal · high protein\n"
            "- **Paneer bhurji + 2 rotis + cucumber** → ~500 kcal · high protein\n"
            "- **Chole + brown rice + salad** → ~580 kcal · fibre + protein\n"
            "- **Mixed veg + jeera rice + dal** → ~520 kcal · micronutrient-rich\n\n"
            "✅ Aim for 35% of your daily calories at lunch. Include dal or legumes every day for protein.\n\n"
            "*(Demo mode – connect IBM API key for personalised plans)*"
        )

    # ── dinner ────────────────────────────────────────────────────
    if any(k in msg_lower for k in ["dinner", "evening meal", "night meal", "supper"]):
        return (
            "🌙 **Light & Healthy Indian Dinner Ideas**\n\n"
            "- **Moong dal khichdi + raita** → ~380 kcal · easy to digest\n"
            "- **Palak dal + 2 rotis** → ~400 kcal · iron-rich\n"
            "- **Vegetable soup + 2 multigrain rotis** → ~350 kcal · low calorie\n"
            "- **Dalia (broken wheat) with veggies** → ~320 kcal · fibre-rich\n"
            "- **Tofu / paneer stir-fry + chapati** → ~420 kcal · high protein\n\n"
            "✅ Keep dinner light — eat at least 2 hours before bedtime. "
            "Avoid heavy fried foods at night.\n\n"
            "*(Demo mode – connect IBM API key for personalised plans)*"
        )

    # ── protein ───────────────────────────────────────────────────
    if any(k in msg_lower for k in ["protein", "high protein", "muscle", "strength"]):
        return (
            "💪 **High-Protein Indian Vegetarian Foods**\n\n"
            "| Food | Protein per 100g | Best Way to Eat |\n"
            "|---|---|---|\n"
            "| Soybean / Tofu | 36g / 17g | Sabzi, stir-fry |\n"
            "| Paneer | 18g | Sabzi, bhurji, tikka |\n"
            "| Moong dal (cooked) | 7g | Dal, chilla, sprouts |\n"
            "| Chickpeas / Chole | 9g | Curry, salad, hummus |\n"
            "| Rajma | 9g | Rajma chawal |\n"
            "| Greek yogurt / Curd | 10g | Raita, smoothie |\n"
            "| Peanuts | 26g | Poha add-in, chutney |\n"
            "| Quinoa | 14g | Upma, salad base |\n\n"
            "🎯 **Daily protein target:** ~0.8–1.2g per kg body weight. "
            "For muscle gain aim for 1.6–2.0g/kg.\n\n"
            "*(Demo mode – connect IBM API key for personalised analysis)*"
        )

    # ── weight loss ───────────────────────────────────────────────
    if any(k in msg_lower for k in ["weight loss", "lose weight", "slim", "fat loss", "reduce weight"]):
        return (
            "⚖️ **Indian Weight Loss Guide**\n\n"
            "**Daily calorie deficit:** Aim for 300–500 kcal below TDEE.\n\n"
            "**Best foods to eat:**\n"
            "- Dal, sabzi, salads, sprouts, buttermilk\n"
            "- Brown rice or roti over white rice\n"
            "- Fruits (avoid juices — eat whole)\n"
            "- Green tea, chaas, coconut water\n\n"
            "**Foods to limit:**\n"
            "- Fried snacks (samosa, chips, pakoda)\n"
            "- Sweets & mithai\n"
            "- Sugary drinks and packaged foods\n\n"
            "**Sample 1,500 kcal day:**\n"
            "🌅 Moong chilla + chaas (250 kcal) · 🍎 Apple (80 kcal) · "
            "☀️ Dal + 2 rotis + salad (480 kcal) · 🫖 Roasted chana (120 kcal) · "
            "🌙 Khichdi + raita (370 kcal)\n\n"
            "*(Demo mode – connect IBM API key for a fully personalised plan)*"
        )

    # ── calorie / calories ────────────────────────────────────────
    if any(k in msg_lower for k in ["calorie", "calories", "kcal", "how many calories"]):
        return (
            "🔥 **Indian Food Calorie Reference**\n\n"
            "| Food | Serving | Calories |\n"
            "|---|---|---|\n"
            "| Roti (wheat) | 1 medium | ~70 kcal |\n"
            "| Cooked rice | 1 cup | ~200 kcal |\n"
            "| Dal (cooked) | 1 cup | ~120 kcal |\n"
            "| Paneer | 100g | ~265 kcal |\n"
            "| Banana | 1 medium | ~90 kcal |\n"
            "| Curd | 1 cup | ~60 kcal |\n"
            "| Idli | 1 piece | ~40 kcal |\n"
            "| Samosa | 1 piece | ~130 kcal |\n"
            "| Dosa (plain) | 1 | ~120 kcal |\n"
            "| Masala chai (no sugar) | 1 cup | ~40 kcal |\n\n"
            "🎯 Average adult needs 1,800–2,200 kcal/day depending on activity. "
            "Use the **BMI tab** to calculate your exact TDEE.\n\n"
            "*(Demo mode – connect IBM API key for full personalised analysis)*"
        )

    # ── BMI ───────────────────────────────────────────────────────
    if any(k in msg_lower for k in ["bmi", "body mass", "overweight", "underweight", "obese"]):
        return (
            "🏋️ **BMI (Body Mass Index) Guide**\n\n"
            "**Formula:** BMI = weight(kg) ÷ height(m)²\n\n"
            "| BMI Range | Category | What it means |\n"
            "|---|---|---|\n"
            "| < 18.5 | Underweight | Increase calorie intake, see a doctor |\n"
            "| 18.5 – 24.9 | Normal weight | Maintain current healthy habits |\n"
            "| 25.0 – 29.9 | Overweight | Reduce calories, increase activity |\n"
            "| ≥ 30.0 | Obese | Consult a dietitian for a structured plan |\n\n"
            "💡 Use the **BMI & Calories tab** to calculate your exact BMI, "
            "BMR and daily calorie needs instantly!\n\n"
            "*(Demo mode – connect IBM API key for full analysis)*"
        )

    # ── diabetes / diabetic ───────────────────────────────────────
    if any(k in msg_lower for k in ["diabetes", "diabetic", "sugar", "blood sugar", "insulin"]):
        return (
            "🩺 **Diabetic-Friendly Indian Diet Tips**\n\n"
            "**Foods to include:**\n"
            "- Whole grains: brown rice, roti, jowar, bajra, oats\n"
            "- Legumes: dal, rajma, chole (low GI, high protein)\n"
            "- Non-starchy vegetables: spinach, methi, karela, broccoli\n"
            "- Low-fat dairy: curd, chaas\n"
            "- Nuts & seeds in moderation\n\n"
            "**Foods to avoid:**\n"
            "- White rice, maida, refined sugar\n"
            "- Fruit juices, packaged snacks\n"
            "- Fried foods and sweets\n\n"
            "**Sample diabetic-friendly day:**\n"
            "🌅 Methi paratha + curd · ☀️ Moong dal + brown rice + salad · "
            "🌙 Palak dal + 2 rotis + raita\n\n"
            "⚠️ *Always consult your doctor before making dietary changes for diabetes.*\n\n"
            "*(Demo mode – connect IBM API key for personalised plans)*"
        )

    # ── water / hydration ─────────────────────────────────────────
    if any(k in msg_lower for k in ["water", "hydration", "hydrate", "drink"]):
        return (
            "💧 **Hydration Guide for Indians**\n\n"
            "- **Daily target:** 8–10 glasses (2–2.5 litres) for adults\n"
            "- More in summer or if you exercise: up to 3–4 litres\n\n"
            "**Healthy Indian hydration options:**\n"
            "- Chaas / buttermilk — probiotics + electrolytes\n"
            "- Coconut water — natural electrolytes\n"
            "- Nimbu paani (no sugar) — vitamin C\n"
            "- Jaljeera — digestive\n"
            "- Green tea / herbal chai — antioxidants\n"
            "- Plain water (best choice!)\n\n"
            "**Signs you're dehydrated:** dark urine, fatigue, headaches, dry mouth.\n\n"
            "*(Demo mode – connect IBM API key for personalised hydration goals)*"
        )

    # ── meal plan (generic) ───────────────────────────────────────
    if any(k in msg_lower for k in ["meal plan", "diet plan", "one day", "1 day", "daily plan"]):
        profile = _parse_profile_from_msg(msg)
        if profile.get("weight") or profile.get("age") or profile.get("name"):
            return _personalised_fallback(profile)
        return (
            "🥗 **Balanced 1-Day Indian Meal Plan (≈1,800 kcal)**\n\n"
            "🌅 **Breakfast** (≈420 kcal)\n"
            "   Besan chilla (2) + green chutney + 1 glass warm water with lemon\n\n"
            "🍎 **Mid-Morning** (≈150 kcal)\n"
            "   1 apple or pear + 5–6 almonds\n\n"
            "☀️ **Lunch** (≈620 kcal)\n"
            "   2 rotis + dal makhani (small) + aloo gobi sabzi + cucumber raita\n\n"
            "🫖 **Evening Snack** (≈160 kcal)\n"
            "   Roasted makhana (fox nuts) + masala chaas\n\n"
            "🌙 **Dinner** (≈450 kcal)\n"
            "   Moong dal soup + 2 rotis + steamed broccoli & carrots\n\n"
            "💧 Drink 8–10 glasses of water throughout the day.\n\n"
            "*(Demo mode – connect IBM API key for a fully personalised AI-generated plan)*"
        )

    # ── vitamin / nutrient ────────────────────────────────────────
    if any(k in msg_lower for k in ["vitamin", "mineral", "iron", "calcium", "vitamin d", "b12"]):
        return (
            "🌿 **Key Nutrients for Indian Vegetarians**\n\n"
            "| Nutrient | Why it matters | Best Indian sources |\n"
            "|---|---|---|\n"
            "| **Vitamin B12** | Nerve health, energy | Dairy, fortified foods, supplements |\n"
            "| **Iron** | Prevents anaemia | Spinach, lentils, jaggery, sesame |\n"
            "| **Calcium** | Bone strength | Dairy, ragi, sesame, broccoli |\n"
            "| **Vitamin D** | Immunity, bones | Sunlight, fortified milk, mushrooms |\n"
            "| **Omega-3** | Heart & brain | Flaxseeds, walnuts, chia seeds |\n"
            "| **Zinc** | Immunity | Pumpkin seeds, chickpeas, nuts |\n\n"
            "⚠️ *If you're fully vegan, consider B12 and Vitamin D supplements.*\n\n"
            "*(Demo mode – connect IBM API key for a full nutritional analysis)*"
        )

    # ── generic / catch-all ───────────────────────────────────────
    return (
        "👋 **Namaste! I'm NutriBot** — your AI nutrition companion.\n\n"
        "Here are some things you can ask me:\n\n"
        "- 🗓️ *\"Give me a 7-day Indian vegetarian meal plan\"*\n"
        "- 🍳 *\"What are healthy Indian breakfast options?\"*\n"
        "- ⚖️ *\"How can I lose weight on an Indian diet?\"*\n"
        "- 💪 *\"Which Indian foods are high in protein?\"*\n"
        "- 🔥 *\"How many calories does dal chawal have?\"*\n"
        "- 🩺 *\"What should a diabetic eat?\"*\n"
        "- 💧 *\"How much water should I drink daily?\"*\n"
        "- 🌿 *\"Which vitamins do vegetarians often lack?\"*\n\n"
        "Or use the **tabs** above — Meal Planner, BMI Calculator, Food Analyser — for specific tools.\n\n"
        "*(Demo mode – connect IBM API key in `.env` for full AI-powered responses)*"
    )


# ─────────────────────────────────────────────────────────────────────────────
#  BMI helper
# ─────────────────────────────────────────────────────────────────────────────
def calculate_bmi(weight_kg: float, height_cm: float) -> dict:
    height_m = height_cm / 100
    bmi = round(weight_kg / (height_m ** 2), 1)
    if bmi < 18.5:
        cat, color = "Underweight", "#3b82f6"
    elif bmi < 25:
        cat, color = "Normal weight", "#22c55e"
    elif bmi < 30:
        cat, color = "Overweight", "#f59e0b"
    else:
        cat, color = "Obese", "#ef4444"
    return {"bmi": bmi, "category": cat, "color": color}


def calculate_tdee(weight: float, height: float, age: int, gender: str, activity: str) -> dict:
    """Harris-Benedict BMR → TDEE."""
    if gender.lower() in ("male", "m"):
        bmr = 88.36 + (13.4 * weight) + (4.8 * height) - (5.7 * age)
    else:
        bmr = 447.6 + (9.2 * weight) + (3.1 * height) - (4.3 * age)

    activity_map = {
        "sedentary": 1.2, "light": 1.375, "moderate": 1.55,
        "active": 1.725, "very_active": 1.9,
    }
    factor = activity_map.get(activity.lower(), 1.55)
    tdee = round(bmr * factor)
    return {
        "bmr": round(bmr),
        "tdee": tdee,
        "weight_loss": tdee - 500,
        "weight_gain": tdee + 300,
    }


# ─────────────────────────────────────────────────────────────────────────────
#  Routes
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html", agent_name=AGENT_INSTRUCTIONS["agent_name"])


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    # Persist profile & history in session
    if "history" not in session:
        session["history"] = []
    if "profile" not in session:
        session["profile"] = {}

    # Allow profile updates via chat payload
    if data.get("profile"):
        session["profile"] = {**session["profile"], **data["profile"]}

    context = {"profile": session["profile"], "history": session["history"]}
    bot_reply = call_watsonx(user_message, context)

    session["history"].append({"user": user_message, "bot": bot_reply})
    session["history"] = session["history"][-20:]       # keep last 20 turns
    session.modified = True

    return jsonify({
        "reply": bot_reply,
        "timestamp": datetime.now().strftime("%H:%M"),
    })


@app.route("/api/bmi", methods=["POST"])
def bmi():
    data = request.get_json(silent=True) or {}
    try:
        weight = float(data["weight"])
        height = float(data["height"])
        age    = int(data.get("age", 30))
        gender = data.get("gender", "male")
        activity = data.get("activity", "moderate")
    except (KeyError, ValueError, TypeError):
        return jsonify({"error": "Provide weight (kg) and height (cm)"}), 400

    result = {**calculate_bmi(weight, height), **calculate_tdee(weight, height, age, gender, activity)}
    return jsonify(result)


@app.route("/api/meal-plan", methods=["POST"])
def meal_plan():
    data = request.get_json(silent=True) or {}
    profile = data.get("profile", {})
    days    = int(data.get("days", 7))
    goal    = data.get("goal", "balanced")
    cuisine = data.get("cuisine", "Indian")

    prompt = (
        f"Generate a detailed {days}-day {cuisine} {goal} meal plan. "
        f"Profile: {json.dumps(profile)}. "
        "Include breakfast, mid-morning snack, lunch, evening snack, and dinner for each day. "
        "Show approximate calories per meal and daily total. Format clearly."
    )
    session.setdefault("profile", {})
    reply = call_watsonx(prompt, {"profile": profile, "history": []})
    return jsonify({"meal_plan": reply, "days": days})


@app.route("/api/family-plan", methods=["POST"])
def family_plan():
    data    = request.get_json(silent=True) or {}
    members = data.get("members", [])
    if not members:
        return jsonify({"error": "Provide at least one family member"}), 400

    member_summary = "; ".join(
        f"{m.get('name', 'Member')} (age {m.get('age', '?')}, {m.get('goal', 'healthy eating')})"
        for m in members
    )
    prompt = (
        f"Create a family nutrition plan for: {member_summary}. "
        "Give individual recommendations for each member covering daily calories, "
        "key nutrients, and a sample Indian meal suitable for the whole family. "
        "Highlight any age-specific considerations."
    )
    reply = call_watsonx(prompt, {"profile": {}, "history": []})
    return jsonify({"family_plan": reply})


@app.route("/api/analyze", methods=["POST"])
def analyze():
    data  = request.get_json(silent=True) or {}
    foods = data.get("foods", "")
    if not foods:
        return jsonify({"error": "Provide food items to analyse"}), 400

    prompt = (
        f"Analyse the nutritional content of: {foods}. "
        "Provide: total calories, macros (carbs, protein, fat in grams), "
        "key vitamins/minerals, healthiness score (1-10), and improvement suggestions."
    )
    reply = call_watsonx(prompt, {"profile": session.get("profile", {}), "history": []})
    return jsonify({"analysis": reply})


@app.route("/api/profile", methods=["GET", "POST"])
def profile():
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        session["profile"] = data
        session.modified = True
        return jsonify({"status": "saved", "profile": session["profile"]})
    return jsonify(session.get("profile", {}))


@app.route("/api/clear", methods=["POST"])
def clear():
    session.clear()
    return jsonify({"status": "cleared"})


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "agent": AGENT_INSTRUCTIONS["agent_name"],
        "model": "ibm/granite-13b-instruct-v2",
        "timestamp": datetime.utcnow().isoformat(),
    })


# ─────────────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_ENV", "development") == "development"
    print(f"\n🥗  {AGENT_INSTRUCTIONS['agent_name']} is running  →  http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
