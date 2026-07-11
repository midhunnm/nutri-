/* ═══════════════════════════════════════════════════
   NutriBot – app.js  (Medical Dashboard redesign)
   Tab nav · sidebar · chat · BMI · meal planner
   family plan · food analyser · profile · dark mode
═══════════════════════════════════════════════════ */
'use strict';

// ── Marked.js ─────────────────────────────────────
if (typeof marked !== 'undefined') {
  marked.setOptions({ breaks: true, gfm: true });
}
const md = txt => (typeof marked !== 'undefined') ? marked.parse(txt) : txt;

// ── Set initial chat time ─────────────────────────
const initTime = document.getElementById('initTime');
if (initTime) initTime.textContent = now();

// ══════════════════════════════════════════════════
// 1. TAB NAVIGATION  (sidebar icons + topbar tabs + bottom nav)
// ══════════════════════════════════════════════════
const sidebarBtns  = document.querySelectorAll('.is-btn[data-tab]');
const topbarTabs   = document.querySelectorAll('.ttab[data-tab]');
const bottomBtns   = document.querySelectorAll('.bnav-btn[data-tab]');
const tabPanes     = document.querySelectorAll('.tab-pane');

function switchTab(tabId) {
  sidebarBtns.forEach(b => b.classList.toggle('active', b.dataset.tab === tabId));
  topbarTabs.forEach(b => b.classList.toggle('active', b.dataset.tab === tabId));
  bottomBtns.forEach(b => b.classList.toggle('active', b.dataset.tab === tabId));
  tabPanes.forEach(p => p.classList.toggle('active', p.id === `tab-${tabId}`));
  closeSidebar();
}

sidebarBtns.forEach(b => b.addEventListener('click', () => switchTab(b.dataset.tab)));
topbarTabs.forEach(b  => b.addEventListener('click', () => switchTab(b.dataset.tab)));
bottomBtns.forEach(b  => b.addEventListener('click', () => switchTab(b.dataset.tab)));

// expose for inline onclick (consult button)
window.switchTab = switchTab;

// ══════════════════════════════════════════════════
// 2. MOBILE SIDEBAR
// ══════════════════════════════════════════════════
const sidenav        = document.getElementById('sidenav');
const sidebarOverlay = document.getElementById('sidebarOverlay');
const sidebarToggle  = document.getElementById('sidebarToggle');

function openSidebar() {
  sidenav.classList.add('open');
  sidebarOverlay.classList.add('active');
  document.body.style.overflow = 'hidden';
}
function closeSidebar() {
  sidenav.classList.remove('open');
  sidebarOverlay.classList.remove('active');
  document.body.style.overflow = '';
}

if (sidebarToggle)  sidebarToggle.addEventListener('click', openSidebar);
if (sidebarOverlay) sidebarOverlay.addEventListener('click', closeSidebar);

// ══════════════════════════════════════════════════
// 3. DARK MODE
// ══════════════════════════════════════════════════
const themeToggle  = document.getElementById('themeToggle');
const themeIcon    = document.getElementById('themeIcon');
const themeToggle2 = document.getElementById('themeToggle2');
const themeIcon2   = document.getElementById('themeIcon2');
const html         = document.documentElement;

function applyTheme(dark) {
  html.setAttribute('data-theme', dark ? 'dark' : 'light');
  const cls = dark ? 'bi bi-sun-fill' : 'bi bi-moon-stars-fill';
  if (themeIcon)  themeIcon.className  = cls;
  if (themeIcon2) themeIcon2.className = cls;
  localStorage.setItem('nutribot-theme', dark ? 'dark' : 'light');
}
applyTheme(localStorage.getItem('nutribot-theme') === 'dark');
themeToggle.addEventListener('click', () => {
  applyTheme(html.getAttribute('data-theme') !== 'dark');
});
if (themeToggle2) {
  themeToggle2.addEventListener('click', () => {
    applyTheme(html.getAttribute('data-theme') !== 'dark');
  });
}

// ══════════════════════════════════════════════════
// 4. HELPERS
// ══════════════════════════════════════════════════
function setLoading(btn, loading) {
  if (loading) {
    btn.disabled = true;
    btn.dataset.origHtml = btn.innerHTML;
    btn.innerHTML = '<span class="spinner-sm"></span> Thinking…';
  } else {
    btn.disabled = false;
    btn.innerHTML = btn.dataset.origHtml || btn.innerHTML;
  }
}

function showResult(id, html) {
  const box = document.getElementById(id);
  box.innerHTML = html;
  box.classList.remove('d-none');
  box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

async function apiFetch(url, body) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

function escapeHtml(str) {
  return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}
function now() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

// ══════════════════════════════════════════════════
// 5. CHAT
// ══════════════════════════════════════════════════
const chatMessages    = document.getElementById('chatMessages');
const chatInput       = document.getElementById('chatInput');
const sendBtn         = document.getElementById('sendBtn');
const typingIndicator = document.getElementById('typingIndicator');

function appendMsg(role, text, time) {
  const isUser = role === 'user';
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  div.innerHTML = `
    <div class="msg-av ${isUser ? '' : 'bot-av'}"><i class="bi ${isUser ? 'bi-person-fill' : 'bi-robot'}"></i></div>
    <div class="msg-content">
      <div class="msg-bubble">${isUser ? escapeHtml(text) : md(text)}</div>
      <div class="msg-time">${time || now()}</div>
    </div>`;
  chatMessages.appendChild(div);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

async function sendMessage(text) {
  text = text.trim();
  if (!text) return;
  appendMsg('user', text);
  chatInput.value = '';
  chatInput.style.height = 'auto';
  sendBtn.disabled = true;
  typingIndicator.classList.remove('d-none');
  chatMessages.scrollTop = chatMessages.scrollHeight;

  try {
    const data = await apiFetch('/api/chat', { message: text, profile: getProfile() });
    typingIndicator.classList.add('d-none');
    appendMsg('bot', data.reply, data.timestamp);
  } catch {
    typingIndicator.classList.add('d-none');
    appendMsg('bot', '⚠️ Sorry, I encountered an error. Please try again.');
  } finally {
    sendBtn.disabled = false;
    chatInput.focus();
  }
}

sendBtn.addEventListener('click', () => sendMessage(chatInput.value));
chatInput.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(chatInput.value); }
});
chatInput.addEventListener('input', function () {
  this.style.height = 'auto';
  this.style.height = Math.min(this.scrollHeight, 120) + 'px';
});

// Chips
document.addEventListener('click', e => {
  const chipMsg     = e.target.closest('.chip[data-msg]');
  const chipAnalyze = e.target.closest('.chip[data-analyze]');
  if (chipMsg)     { chatInput.value = chipMsg.dataset.msg;         sendMessage(chipMsg.dataset.msg); }
  if (chipAnalyze) { document.getElementById('analyzeInput').value = chipAnalyze.dataset.analyze; }
});

// Clear chat
document.getElementById('clearChat').addEventListener('click', async () => {
  if (!confirm('Clear chat history?')) return;
  await fetch('/api/clear', { method: 'POST' });
  chatMessages.innerHTML = '';
  appendMsg('bot', '🗑️ Chat cleared. How can I help you today?');
});

// ══════════════════════════════════════════════════
// 6. NEXT-MEAL LABEL (dashboard live clock)
// ══════════════════════════════════════════════════
const meals = [
  { label: 'Breakfast',     hour: 7,  min: 0  },
  { label: 'Mid-Morning',   hour: 10, min: 30 },
  { label: 'Lunch',         hour: 13, min: 0  },
  { label: 'Evening Snack', hour: 16, min: 30 },
  { label: 'Dinner',        hour: 19, min: 30 },
];

function updateNextMeal() {
  const lbl = document.getElementById('nextMealLabel');
  if (!lbl) return;
  const now2 = new Date();
  const mins = now2.getHours() * 60 + now2.getMinutes();
  const next = meals.find(m => m.hour * 60 + m.min > mins) || meals[0];
  const t = next.hour > 12
    ? `${next.hour - 12}:${String(next.min).padStart(2,'0')} PM`
    : `${next.hour}:${String(next.min).padStart(2,'0')} AM`;
  lbl.textContent = `${next.label} · ${t}`;
}
updateNextMeal();
setInterval(updateNextMeal, 60000);

// ══════════════════════════════════════════════════
// 7. BMI CALCULATOR
// ══════════════════════════════════════════════════
document.getElementById('calcBMI').addEventListener('click', async () => {
  const weight   = parseFloat(document.getElementById('bmi-weight').value);
  const height   = parseFloat(document.getElementById('bmi-height').value);
  const age      = parseInt(document.getElementById('bmi-age').value)  || 30;
  const gender   = document.getElementById('bmi-gender').value;
  const activity = document.getElementById('bmi-activity').value;

  if (!weight || !height) { alert('Please enter both weight and height.'); return; }

  const btn = document.getElementById('calcBMI');
  setLoading(btn, true);

  try {
    const d = await apiFetch('/api/bmi', { weight, height, age, gender, activity });
    renderBMI(d);
    // Update dashboard widgets
    document.getElementById('db-bmi-val').textContent   = d.bmi;
    document.getElementById('db-calories').textContent  = d.tdee.toLocaleString();
    document.getElementById('db-protein').textContent   = Math.round(weight * 1.2) + 'g';
    document.getElementById('mc-bmi').textContent       = d.bmi;
    document.getElementById('mc-calories').textContent  = d.tdee.toLocaleString();
    document.getElementById('mc-protein').textContent   = Math.round(weight * 1.2);
  } catch {
    alert('Calculation failed. Please try again.');
  } finally {
    setLoading(btn, false);
  }
});

function renderBMI(d) {
  const box = document.getElementById('bmiResult');
  // Remove tf-header and replace content with result
  box.innerHTML = `
    <div class="tf-header"><i class="bi bi-heart-pulse-fill"></i> Your Results</div>
    <div class="bmi-result-inner">
      <div class="bmi-dial text-center">
        <div class="bmi-number" style="color:${d.color}">${d.bmi}</div>
        <div class="bmi-cat-label" style="color:${d.color}">${d.category}</div>
        <div class="bmi-subtitle">Body Mass Index</div>
      </div>
      <div class="bmi-stats-grid">
        <div class="bmi-stat">
          <div class="bmi-stat-val">${d.bmr.toLocaleString()}</div>
          <div class="bmi-stat-lbl">BMR kcal/day</div>
        </div>
        <div class="bmi-stat">
          <div class="bmi-stat-val">${d.tdee.toLocaleString()}</div>
          <div class="bmi-stat-lbl">TDEE kcal/day</div>
        </div>
        <div class="bmi-stat">
          <div class="bmi-stat-val">${d.weight_loss.toLocaleString()}</div>
          <div class="bmi-stat-lbl">Weight Loss</div>
        </div>
        <div class="bmi-stat">
          <div class="bmi-stat-val">${d.weight_gain.toLocaleString()}</div>
          <div class="bmi-stat-lbl">Muscle Gain</div>
        </div>
      </div>
    </div>`;
}

// ══════════════════════════════════════════════════
// 8. MEAL PLANNER
// ══════════════════════════════════════════════════
document.getElementById('generateMealPlan').addEventListener('click', async () => {
  const btn     = document.getElementById('generateMealPlan');
  const days    = document.getElementById('mp-days').value;
  const goal    = document.getElementById('mp-goal').value;
  const cuisine = document.getElementById('mp-cuisine').value;

  setLoading(btn, true);
  document.getElementById('mealPlanResult').classList.add('d-none');

  try {
    const d = await apiFetch('/api/meal-plan', { days, goal, cuisine, profile: getProfile() });
    showResult('mealPlanResult', md(d.meal_plan));
  } catch {
    showResult('mealPlanResult', '<p style="color:var(--red)">⚠️ Failed to generate meal plan. Please try again.</p>');
  } finally {
    setLoading(btn, false);
  }
});

// ══════════════════════════════════════════════════
// 9. FAMILY PLAN
// ══════════════════════════════════════════════════
document.getElementById('addMember').addEventListener('click', () => {
  const row = document.createElement('div');
  row.className = 'family-row';
  row.innerHTML = `
    <input type="text"   class="tf-input" placeholder="Name"  data-field="name"/>
    <input type="number" class="tf-input" placeholder="Age"   data-field="age" min="1" max="120"/>
    <select class="tf-select" data-field="goal">
      <option value="healthy eating">Healthy Eating</option>
      <option value="weight loss">Weight Loss</option>
      <option value="growth">Growth (kids)</option>
      <option value="senior health">Senior Health</option>
    </select>
    <select class="tf-select" data-field="diet">
      <option value="vegetarian">Vegetarian</option>
      <option value="non-vegetarian">Non-vegetarian</option>
      <option value="vegan">Vegan</option>
    </select>
    <button class="remove-btn remove-member"><i class="bi bi-x-lg"></i></button>`;
  document.getElementById('familyMembers').appendChild(row);
});

document.getElementById('familyMembers').addEventListener('click', e => {
  const btn = e.target.closest('.remove-member');
  if (btn) {
    const rows = document.querySelectorAll('.family-row');
    if (rows.length > 1) btn.closest('.family-row').remove();
  }
});

document.getElementById('generateFamilyPlan').addEventListener('click', async () => {
  const btn = document.getElementById('generateFamilyPlan');
  const members = [];
  document.querySelectorAll('.family-row').forEach(row => {
    const m = {};
    row.querySelectorAll('[data-field]').forEach(el => { m[el.dataset.field] = el.value; });
    if (m.name || m.age) members.push(m);
  });

  if (!members.length) { alert('Add at least one family member.'); return; }

  setLoading(btn, true);
  document.getElementById('familyPlanResult').classList.add('d-none');

  try {
    const d = await apiFetch('/api/family-plan', { members });
    showResult('familyPlanResult', md(d.family_plan));
  } catch {
    showResult('familyPlanResult', '<p style="color:var(--red)">⚠️ Failed to generate family plan.</p>');
  } finally {
    setLoading(btn, false);
  }
});

// ══════════════════════════════════════════════════
// 10. FOOD ANALYSER
// ══════════════════════════════════════════════════
document.getElementById('analyzeBtn').addEventListener('click', async () => {
  const btn   = document.getElementById('analyzeBtn');
  const foods = document.getElementById('analyzeInput').value.trim();
  if (!foods) { alert('Please enter some food items to analyse.'); return; }

  setLoading(btn, true);
  document.getElementById('analyzeResult').classList.add('d-none');

  try {
    const d = await apiFetch('/api/analyze', { foods });
    showResult('analyzeResult', md(d.analysis));
  } catch {
    showResult('analyzeResult', '<p style="color:var(--red)">⚠️ Analysis failed. Please try again.</p>');
  } finally {
    setLoading(btn, false);
  }
});

// ══════════════════════════════════════════════════
// 11. PROFILE
// ══════════════════════════════════════════════════
function getProfile() {
  return {
    name:      document.getElementById('p-name').value,
    age:       document.getElementById('p-age').value,
    gender:    document.getElementById('p-gender').value,
    weight:    document.getElementById('p-weight').value,
    height:    document.getElementById('p-height').value,
    goal:      document.getElementById('p-goal').value,
    diet:      document.getElementById('p-diet').value,
    activity:  document.getElementById('p-activity').value,
    allergies: document.getElementById('p-allergies').value,
  };
}

function setProfile(p) {
  if (!p) return;
  const f = (id, v) => { if (v) document.getElementById(id).value = v; };
  f('p-name', p.name); f('p-age', p.age); f('p-gender', p.gender);
  f('p-weight', p.weight); f('p-height', p.height); f('p-goal', p.goal);
  f('p-diet', p.diet); f('p-activity', p.activity); f('p-allergies', p.allergies);
}

fetch('/api/profile').then(r => r.json()).then(setProfile).catch(() => {});

document.getElementById('saveProfile').addEventListener('click', async () => {
  const btn = document.getElementById('saveProfile');
  setLoading(btn, true);
  try {
    await apiFetch('/api/profile', getProfile());
    const ok = document.getElementById('profileSaved');
    ok.classList.remove('d-none');
    setTimeout(() => ok.classList.add('d-none'), 3000);
  } catch {
    alert('Failed to save profile.');
  } finally {
    setLoading(btn, false);
  }
});
