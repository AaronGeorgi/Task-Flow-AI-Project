/**
 * TaskFlow — AI Team Advisor Chat
 * Handles the floating chatbot panel: messaging, API calls, recommendation
 * cards, and auto-assignment flow.
 */

// ─── State ───────────────────────────────────────────────────────────────────
let aiChatOpen           = false;
let aiPendingTask        = null;   // Stores the last task description sent
let aiPendingRanked      = [];     // Stores the last ranked result set
let aiProjects           = [];     // Cached project list for assignment

// ─── Initialise ──────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadAIProjects();
});

async function loadAIProjects() {
  try {
    const res  = await fetch('/api/projects');
    const data = await res.json();
    aiProjects = data.projects || [];
  } catch (e) { /* silently fail – fallback to project id 1 */ }
}

// ─── Toggle panel ────────────────────────────────────────────────────────────
function toggleAIChat() {
  aiChatOpen = !aiChatOpen;
  const panel = document.getElementById('ai-chat-panel');
  const fab   = document.getElementById('ai-chat-fab');
  if (aiChatOpen) {
    panel.classList.add('open');
    fab.classList.add('active');
    // Focus input
    setTimeout(() => {
      const inp = document.getElementById('ai-chat-input');
      if (inp) inp.focus();
    }, 300);
  } else {
    panel.classList.remove('open');
    fab.classList.remove('active');
  }
}

function closeAIChat() {
  aiChatOpen = false;
  document.getElementById('ai-chat-panel').classList.remove('open');
  document.getElementById('ai-chat-fab').classList.remove('active');
}

// ─── Send message ─────────────────────────────────────────────────────────────
function aiChatKeydown(event) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    sendAIMessage();
  }
}

async function sendAIMessage() {
  const input = document.getElementById('ai-chat-input');
  const text  = (input.value || '').trim();
  if (!text) return;

  input.value = '';
  input.style.height = 'auto';

  appendUserBubble(text);
  aiPendingTask = text;

  showAITyping();

  let data = null;
  try {
    const res  = await fetch('/api/ai/recommend', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({ task_description: text })
    });
    data = await res.json();
    removeAITyping();

    if (!data || !data.success) {
      appendAIBubble((data && data.error) || 'Something went wrong. Try again.');
      return;
    }
  } catch (err) {
    removeAITyping();
    appendAIBubble('⚠ Could not reach the server. Make sure the Flask app is running.');
    return;
  }

  try {
    aiPendingRanked = data.ranked || [];
    if (data.chat_response) {
      appendAIBubble(renderMarkdown(data.chat_response));
    }
    if (aiPendingRanked.length > 0) {
      appendRankedCards(aiPendingRanked, text);
    }
  } catch (renderErr) {
    console.error('Error rendering AI chat cards:', renderErr);
  }
}

// ─── Assign action ────────────────────────────────────────────────────────────
async function aiAssignMember(memberName, taskTitle, priority) {
  // Pick best project (first active, or id=1 as fallback)
  const project = aiProjects[0] || { id: 1 };

  showAITyping();

  try {
    const res  = await fetch('/api/ai/assign', {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({
        task_title:    taskTitle,
        assignee_name: memberName,
        project_id:    project.id,
        priority:      priority || 'Medium'
      })
    });
    const data = await res.json();
    removeAITyping();

    if (!data.success) {
      appendAIBubble(data.error || 'Failed to assign task. Try again.');
      return;
    }

    // Mark all assign buttons as done
    document.querySelectorAll('.ai-assign-btn').forEach(btn => {
      btn.disabled = true;
      btn.textContent = 'Assigned ✓';
    });

    appendAIBubble(renderMarkdown(data.chat_response));

    // Toast notification
    if (typeof showToast === 'function') {
      showToast(`✅ Task assigned to ${memberName}`, 'success');
    }

    // Refresh projects/tasks in background if those functions exist
    if (typeof loadProjects === 'function') loadProjects();
    if (typeof loadNotifications === 'function') loadNotifications();

  } catch (err) {
    removeAITyping();
    appendAIBubble('⚠ Assignment failed — server error.');
  }
}

// ─── DOM helpers ──────────────────────────────────────────────────────────────
function getMessagesContainer() {
  return document.getElementById('ai-chat-messages');
}

function appendUserBubble(text) {
  const el = document.createElement('div');
  el.className = 'ai-bubble ai-bubble-user';
  el.textContent = text;
  getMessagesContainer().appendChild(el);
  scrollAIChat();
}

function appendAIBubble(html) {
  const el = document.createElement('div');
  el.className = 'ai-bubble ai-bubble-bot';
  el.innerHTML = html;
  getMessagesContainer().appendChild(el);
  scrollAIChat();
}

function showAITyping() {
  if (document.getElementById('ai-typing')) return;
  const el = document.createElement('div');
  el.id        = 'ai-typing';
  el.className = 'ai-bubble ai-bubble-bot ai-typing-indicator';
  el.innerHTML = '<span></span><span></span><span></span>';
  getMessagesContainer().appendChild(el);
  scrollAIChat();
}

function removeAITyping() {
  const el = document.getElementById('ai-typing');
  if (el) el.remove();
}

function scrollAIChat() {
  const c = getMessagesContainer();
  if (c) c.scrollTop = c.scrollHeight;
}

function appendRankedCards(ranked, taskTitle) {
  if (!Array.isArray(ranked) || ranked.length === 0) return;
  const wrap = document.createElement('div');
  wrap.className = 'ai-ranked-list';

  ranked.forEach((m, i) => {
    if (!m) return;
    const priority = i === 0 ? 'High' : 'Medium';
    const skillsList = Array.isArray(m.skills) ? m.skills : [];
    const skillBadges = (m.skill_hits && Array.isArray(m.skill_hits) && m.skill_hits.length)
      ? m.skill_hits.slice(0, 3).map(s =>
          `<span class="ai-skill-badge">${s}</span>`).join('')
      : skillsList.slice(0, 3).map(s =>
          `<span class="ai-skill-badge ai-skill-dim">${s}</span>`).join('');

    const scoreNum = parseFloat(m.score) || 75;
    const scoreColor = scoreNum >= 70 ? '#22c55e'
                     : scoreNum >= 45 ? '#f59e0b'
                     : '#ef4444';

    const statusDot = m.status === 'Active'
      ? '<span class="ai-status-dot active"></span>'
      : '<span class="ai-status-dot away"></span>';

    const estTime = m.estimated_time || '4h';
    const reasonText = m.reason || m.primary_reason || (Array.isArray(m.reasons) && m.reasons[0]) || '✓ Qualified for task execution';
    const sig = m.signals || {};
    const sigSkill = sig.skill ?? 75;
    const sigAvail = sig.availability ?? 80;
    const sigPerf  = sig.performance ?? 85;
    const sigRel   = sig.reliability ?? 90;

    const card = document.createElement('div');
    card.className = `ai-member-card${i === 0 ? ' ai-top-pick' : ''}`;
    card.innerHTML = `
      ${i === 0 ? '<div class="ai-top-badge">⭐ Best Match</div>' : ''}
      <div class="ai-card-main">
        <div class="ai-card-avatar">${m.avatar || 'TM'}</div>
        <div class="ai-card-info">
          <div class="ai-card-name">${statusDot} ${m.name || 'Team Member'}</div>
          <div class="ai-card-role">${m.role || 'Member'} · ${m.active_tasks ?? 0} active task${(m.active_tasks ?? 0) !== 1 ? 's' : ''}</div>
          <div class="ai-skill-badges">${skillBadges}</div>
        </div>
        <div class="ai-card-score">
          <div class="ai-score-num" style="color:${scoreColor}">${scoreNum}</div>
          <div class="ai-score-label">/ 100</div>
          <div class="ai-stars">${m.stars || '★★★★☆'}</div>
        </div>
      </div>
      <div class="ai-card-meta">
        <span class="ai-est-time">⏱ Est. ${estTime}</span>
        <span class="ai-reason-text">${reasonText}</span>
      </div>
      <div class="ai-score-bar-wrap">
        <div class="ai-score-bar" style="width:${scoreNum}%; background:${scoreColor}"></div>
      </div>
      <div class="ai-signal-row">
        <span title="Skill match">🎯 ${sigSkill}%</span>
        <span title="Availability">📅 ${sigAvail}%</span>
        <span title="Performance">⚡ ${sigPerf}%</span>
        <span title="Reliability">✅ ${sigRel}%</span>
      </div>
      <button class="ai-assign-btn${i === 0 ? ' ai-assign-primary' : ''}"
              id="ai-assign-btn-${i}"
              onclick="aiAssignMember('${m.name.replace(/'/g, "\\'")}',
                                     '${taskTitle.replace(/'/g, "\\'")}',
                                     '${priority}')">
        Assign to ${m.name.split(' ')[0]} →
      </button>
    `;
    wrap.appendChild(card);
  });

  getMessagesContainer().appendChild(wrap);
  scrollAIChat();
}

// ─── Minimal Markdown renderer (bold + newlines only) ─────────────────────────
function renderMarkdown(text) {
  return text
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br>');
}

// ─── Auto-resize textarea ─────────────────────────────────────────────────────
function aiInputAutoResize(el) {
  el.style.height = 'auto';
  el.style.height = Math.min(el.scrollHeight, 120) + 'px';
}
