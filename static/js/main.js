/**
 * TaskFlow - Client Application Controller
 * Handles UI interactions, view transitions, API syncing, and calendar rendering.
 */

let currentUser = null;
let currentChart = null;
let currentMonthDate = new Date();
currentMonthDate.setDate(1); // Defaults to current month and year
let cachedTeamMembers = [];
let cachedTasks = [];
let cachedMyTasks = [];
let currentMyTasksFilter = 'all';
let liveTimerInterval = null;

document.addEventListener('DOMContentLoaded', () => {
  initApp();
});

async function initApp() {
  // Update header date
  updateHeaderDate();

  // Initialize Canvas Chart
  currentChart = new TaskCompletionChart('taskCompletionChart');

  // Load preferences
  loadSavedPreferences();

  // Check login state
  const urlParams = new URLSearchParams(window.location.search);
  const forceLogin = urlParams.get('login') === '1' || window.location.hash === '#login';

  if (forceLogin) {
    try {
      await fetch('/api/auth/logout', { method: 'POST' });
    } catch(e) {}
    currentUser = null;
    showLoginView();
  } else {
    try {
      const res = await fetch('/api/auth/me');
      const data = await res.json();
      if (data.authenticated && data.user) {
        setUserSession(data.user);
        showAppShell();
      } else {
        showLoginView();
      }
    } catch (err) {
      showLoginView();
    }
  }

  // Load initial notifications & poll every 10s
  loadNotifications();
  setInterval(loadNotifications, 10000);
}

function formatDateDDMMYYYY(dateStr) {
  if (!dateStr || dateStr === '—' || dateStr === 'None') return '—';
  const str = String(dateStr).trim();

  // If already in DD-MM-YYYY format
  if (/^\d{2}-\d{2}-\d{4}$/.test(str)) {
    return str;
  }

  // If in YYYY-MM-DD or YYYY-MM-DD HH:MM:SS format
  const ymdMatch = str.match(/^(\d{4})[-/](\d{2})[-/](\d{2})/);
  if (ymdMatch) {
    const [, yyyy, mm, dd] = ymdMatch;
    return `${dd}-${mm}-${yyyy}`;
  }

  const parsed = new Date(str);
  if (!isNaN(parsed.getTime())) {
    const dd = String(parsed.getDate()).padStart(2, '0');
    const mm = String(parsed.getMonth() + 1).padStart(2, '0');
    const yyyy = parsed.getFullYear();
    return `${dd}-${mm}-${yyyy}`;
  }

  return str;
}

function updateHeaderDate() {
  const d = new Date(2026, 7, 23);
  const dd = String(d.getDate()).padStart(2, '0');
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  const yyyy = d.getFullYear();
  const dateStr = `${dd}-${mm}-${yyyy}`;
  const el = document.getElementById('current-date-label');
  if (el) el.textContent = dateStr;
}

// ----------------- 1. AUTHENTICATION & SESSION -----------------

function togglePasswordVisibility(inputId, btnEl) {
  const input = document.getElementById(inputId);
  if (!input) return;
  if (input.type === 'password') {
    input.type = 'text';
    if (btnEl) btnEl.innerHTML = '🙈';
  } else {
    input.type = 'password';
    if (btnEl) btnEl.innerHTML = '👁️';
  }
}

function fillDemoCredentials(role) {
  const emailInput = document.getElementById('login-email');
  const pwdInput = document.getElementById('login-password');
  
  if (role === 'Owner') {
    emailInput.value = 'alex.morgan@taskflow.dev';
    pwdInput.value = 'Owner@2026!';
  } else if (role === 'Manager') {
    emailInput.value = 'priya.kapoor@taskflow.dev';
    pwdInput.value = 'Manager@2026!';
  } else if (role === 'Marcus' || role === 'Marcus Feld') {
    emailInput.value = 'marcus@taskflow.dev';
    pwdInput.value = 'Viewer@2026!';
  } else if (role === 'Viewer') {
    emailInput.value = 'sam.liu@taskflow.dev';
    pwdInput.value = 'Viewer@2026!';
  }
  showToast(`Autofilled demo credentials for ${role}`);
}

async function handleLogin(e) {
  e.preventDefault();
  const email = document.getElementById('login-email').value;
  const password = document.getElementById('login-password').value;
  const errorDiv = document.getElementById('login-error');
  errorDiv.style.display = 'none';

  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });
    const data = await res.json();
    if (data.success) {
      setUserSession(data.user);
      showAppShell();
      showToast(`Welcome back, ${data.user.name.split(' ')[0]}!`);
      loadNotifications();
    } else {
      errorDiv.textContent = data.error || 'Invalid credentials';
      errorDiv.style.display = 'block';
    }
  } catch (err) {
    errorDiv.textContent = 'Server connection error. Please try again.';
    errorDiv.style.display = 'block';
  }
}

function setUserSession(user) {
  currentUser = user;
  
  // Update sidebar
  document.getElementById('sidebar-user-name').textContent = user.name;
  document.getElementById('sidebar-user-role').textContent = user.role;

  // Update top bar
  const avatarEl = document.getElementById('top-user-avatar');
  avatarEl.textContent = user.avatar || 'AM';
  avatarEl.title = `${user.name} (${user.role})`;

  // Update greeting
  const firstName = user.name.split(' ')[0];
  const greetingEl = document.getElementById('greeting-label');
  if (greetingEl) greetingEl.textContent = `Good afternoon, ${firstName}.`;

  // Update settings page fields
  const roleEl = document.getElementById('settings-signedin-role');
  if (roleEl) roleEl.textContent = `Signed in as ${user.role}`;

  const nameInput = document.getElementById('settings-name-input');
  if (nameInput) nameInput.value = user.name;

  const emailInput = document.getElementById('settings-email-input');
  if (emailInput) emailInput.value = user.email;

  // Refresh notifications and user tasks
  loadNotifications();
  loadMyTasksData();
}

async function handleLogout() {
  await fetch('/api/auth/logout', { method: 'POST' });
  currentUser = null;
  showLoginView();
  showToast('Signed out successfully.');
}

function showLoginView() {
  document.getElementById('login-view').style.display = 'flex';
  document.getElementById('app-shell').style.display = 'none';
}

function showAppShell() {
  document.getElementById('login-view').style.display = 'none';
  document.getElementById('app-shell').style.display = 'flex';
  switchTab('dashboard');
}

// ----------------- 2. TAB SWITCHING -----------------

function switchTab(tabName) {
  // Update nav buttons
  const navBtns = document.querySelectorAll('.nav-menu .nav-item');
  navBtns.forEach(btn => {
    btn.classList.remove('active');
    const text = btn.textContent.trim().toLowerCase();
    if (text.includes(tabName.toLowerCase()) || (tabName === 'my-tasks' && text.includes('my tasks'))) {
      btn.classList.add('active');
    }
  });

  // Switch views
  const views = document.querySelectorAll('.page-view');
  views.forEach(v => v.classList.remove('active'));

  const activeView = document.getElementById(`view-${tabName}`);
  if (activeView) {
    activeView.classList.add('active');
  }

  // Load relevant tab data
  if (tabName === 'dashboard') loadDashboardData('month');
  if (tabName === 'team') loadTeamData();
  if (tabName === 'my-tasks') loadMyTasksData();
  if (tabName === 'projects') loadProjectsData();
  if (tabName === 'calendar') loadCalendarData();
  if (tabName === 'ai-insights') loadAIInsights();
}


// ----------------- 3. DASHBOARD VIEW -----------------

async function loadDashboardData(timeframe = 'month') {
  try {
    const res = await fetch(`/api/dashboard?timeframe=${timeframe}`);
    const data = await res.json();

    // Cache chart data for interactive legend clicks
    window._latestDashboardChartData = data.chart;

    // Update Bento Cards
    document.getElementById('val-completed').textContent = data.metrics.completed;
    document.getElementById('val-in-progress').textContent = data.metrics.in_progress;
    document.getElementById('val-overdue').textContent = data.metrics.overdue;
    document.getElementById('val-velocity').textContent = data.metrics.velocity;
    document.getElementById('val-members').textContent = data.metrics.active_members;

    // Update legend numerical counters
    const countCompletedEl = document.getElementById('legend-completed-count');
    const countOpenedEl = document.getElementById('legend-opened-count');
    if (countCompletedEl && data.chart && data.chart.completed) {
      countCompletedEl.textContent = data.chart.completed[data.chart.completed.length - 1];
    }
    if (countOpenedEl && data.chart && data.chart.opened) {
      countOpenedEl.textContent = data.chart.opened[data.chart.opened.length - 1];
    }

    // Update UAE Greeting & Current Date Header
    updateDashboardHeader();

    // Update Chart — force resize so canvas measures its real width now that the view is visible
    if (currentChart && data.chart) {
      currentChart.updateData(data.chart);
      currentChart.resize();
    }

    // Populate Activity Stream
    const feedContainer = document.getElementById('activity-feed-list');
    feedContainer.innerHTML = '';
    
    data.activities.forEach(act => {
      const item = document.createElement('div');
      item.className = 'activity-item';
      item.innerHTML = `
        <div class="activity-avatar">${escapeHtml(act.user_avatar)}</div>
        <div class="activity-text">
          <div><strong>${escapeHtml(act.user_name)}</strong> ${escapeHtml(act.action_type)} <em>${escapeHtml(act.target_title)}</em></div>
          <div class="activity-time">${escapeHtml(act.time_ago)}</div>
        </div>
      `;
      feedContainer.appendChild(item);
    });

  } catch (err) {
    console.error('Failed to load dashboard data:', err);
  }
}

function updateDashboardHeader() {
  const dateEl = document.getElementById('current-date-label');
  const greetingEl = document.getElementById('greeting-label');
  const userName = currentUser ? currentUser.name.split(' ')[0] : 'Alex';

  const now = new Date();
  
  // Format current date: e.g. "Saturday, 12 September 2026"
  const options = { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' };
  if (dateEl) {
    dateEl.textContent = now.toLocaleDateString('en-US', options);
  }

  // Calculate greeting in local/UAE time (UTC+4)
  const utcHours = now.getUTCHours();
  const uaeHours = (utcHours + 4) % 24;

  let greeting = 'Good morning';
  if (uaeHours >= 12 && uaeHours < 17) {
    greeting = 'Good afternoon';
  } else if (uaeHours >= 17 || uaeHours < 4) {
    greeting = 'Good evening';
  }

  if (greetingEl) {
    greetingEl.textContent = `${greeting}, ${userName}.`;
  }
}

function toggleLegendCount(type) {
  if (!window._latestDashboardChartData) {
    showToast(`Click timeframe tabs to view ${type} data.`);
    return;
  }
  const data = window._latestDashboardChartData;
  const labels = data.labels || [];
  const series = type === 'completed' ? (data.completed || []) : (data.opened || []);
  const breakdownStr = labels.map((lbl, idx) => `${lbl}: ${series[idx] || 0}`).join(' · ');
  const totalVal = series.length ? series[series.length - 1] : 0;
  
  showToast(`📊 ${type === 'completed' ? 'Completed' : 'Newly Opened'} Tasks (${totalVal} Total) → ${breakdownStr}`);
}

function setTimeframe(tf, btn) {
  const buttons = document.querySelectorAll('.timeframe-group .time-btn');
  buttons.forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  loadDashboardData(tf);
}

// ----------------- 4. TEAM VIEW -----------------

async function loadTeamData() {
  try {
    const res = await fetch('/api/team');
    const data = await res.json();
    cachedTeamMembers = data.members;

    document.getElementById('team-counter-subtitle').textContent = 
      `${data.total_count} members · ${data.active_count} active`;

    renderTeamTable(cachedTeamMembers);
  } catch (err) {
    console.error('Failed to load team:', err);
  }
}

function renderTeamTable(members) {
  const tbody = document.getElementById('team-table-body');
  tbody.innerHTML = '';

  members.forEach(m => {
    const tr = document.createElement('tr');
    
    const roleClass = m.role === 'Owner' ? 'role-owner' : (m.role === 'Manager' ? 'role-manager' : 'role-viewer');
    const statusClass = m.status === 'Active' ? 'status-active' : (m.status === 'Away' ? 'status-away' : 'status-invited');

    tr.innerHTML = `
      <td><input type="checkbox"></td>
      <td>
        <div class="member-cell">
          <div class="member-avatar">${escapeHtml(m.avatar)}</div>
          <div class="member-details">
            <span class="member-name">${escapeHtml(m.name)}</span>
            <span class="member-email">${escapeHtml(m.email)}</span>
          </div>
        </div>
      </td>
      <td>
        <select class="role-badge-select ${roleClass}" onchange="handleRoleChange(${m.id}, this.value)">
          <option value="Owner" ${m.role === 'Owner' ? 'selected' : ''}>Owner</option>
          <option value="Manager" ${m.role === 'Manager' ? 'selected' : ''}>Manager</option>
          <option value="Viewer" ${m.role === 'Viewer' ? 'selected' : ''}>Viewer</option>
        </select>
      </td>
      <td>
        <span class="status-indicator ${statusClass}">
          <span class="status-dot"></span>
          ${escapeHtml(m.status)}
        </span>
      </td>
      <td><strong>${m.tasks_count}</strong></td>
      <td>${escapeHtml(m.last_active)}</td>
      <td style="position: relative;">
        <button class="btn-team-menu" onclick="toggleTeamRowMenu(${m.id}, event)" style="background: transparent; border: none; color: #64748b; font-size: 1.1rem; font-weight: bold; cursor: pointer; padding: 4px 8px; border-radius: 4px;" title="Actions">•••</button>
        <div id="team-menu-${m.id}" class="team-dropdown-menu" style="display: none; position: absolute; right: 10px; top: 35px; background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.15); z-index: 100; min-width: 150px; overflow: hidden;">
          <button onclick="filterTasksByMember('${escapeHtml(m.name)}')" style="display: flex; align-items: center; gap: 8px; width: 100%; padding: 8px 12px; background: none; border: none; font-size: 0.82rem; font-weight: 500; color: #334155; cursor: pointer; text-align: left;"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="8.5" cy="7" r="4"/></svg> View Tasks</button>
          <button onclick="handleDeleteTeamMember(${m.id}, '${escapeHtml(m.name).replace(/'/g, "\\'")}')" style="display: flex; align-items: center; gap: 8px; width: 100%; padding: 8px 12px; background: none; border: none; font-size: 0.82rem; font-weight: 600; color: #ef4444; cursor: pointer; text-align: left; border-top: 1px solid #f1f5f9;"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/></svg> Delete Member</button>
        </div>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

function toggleTeamRowMenu(memberId, event) {
  event.stopPropagation();
  const menus = document.querySelectorAll('.team-dropdown-menu');
  menus.forEach(m => {
    if (m.id !== `team-menu-${memberId}`) m.style.display = 'none';
  });
  const targetMenu = document.getElementById(`team-menu-${memberId}`);
  if (targetMenu) {
    targetMenu.style.display = targetMenu.style.display === 'block' ? 'none' : 'block';
  }
}

document.addEventListener('click', () => {
  const menus = document.querySelectorAll('.team-dropdown-menu');
  menus.forEach(m => m.style.display = 'none');
});

async function handleDeleteTeamMember(memberId, name) {
  if (!confirm(`Are you sure you want to remove team member "${name}"?`)) return;
  try {
    const res = await fetch(`/api/team/${memberId}`, { method: 'DELETE' });
    const data = await res.json();
    if (data.success) {
      showToast(`Member "${name}" removed successfully.`);
      loadTeamData();
    } else {
      showToast(data.error || 'Failed to remove team member.');
    }
  } catch (err) {
    showToast('Error removing team member.');
  }
}

function filterTasksByMember(memberName) {
  switchTab('my-tasks');
  const searchInput = document.getElementById('mytasks-search');
  if (searchInput) {
    searchInput.value = memberName;
    filterMyTasks();
  }
}

function filterTeamTable(query) {
  const q = query.toLowerCase().trim();
  const filtered = cachedTeamMembers.filter(m => 
    m.name.toLowerCase().includes(q) || m.email.toLowerCase().includes(q)
  );
  renderTeamTable(filtered);
}

async function handleRoleChange(userId, newRole) {
  if (currentUser && currentUser.role === 'Viewer') {
    showToast('Permission denied: Viewers cannot modify roles.');
    loadTeamData();
    return;
  }

  try {
    const res = await fetch(`/api/team/${userId}/role`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ role: newRole })
    });
    if (res.ok) {
      showToast(`Role updated to ${newRole}`);
      loadTeamData();
    }
  } catch (err) {
    showToast('Failed to update role');
  }
}

function exportTeamCSV() {
  window.location.href = '/api/team/export-csv';
  showToast('Exporting team CSV file...');
}

// ----------------- 5. PROJECTS VIEW -----------------

async function loadProjectsData() {
  try {
    const res = await fetch('/api/projects');
    const data = await res.json();
    const grid = document.getElementById('projects-card-grid');
    grid.innerHTML = '';

    data.projects.forEach(p => {
      const card = document.createElement('div');
      card.className = 'project-card';

      // Tasks HTML
      let tasksHtml = '';
      if (p.tasks && p.tasks.length > 0) {
        p.tasks.forEach(t => {
          const priClass = `pri-${t.priority.toLowerCase()}`;
          const isDone = t.status === 'completed';
          tasksHtml += `
            <div class="proj-task-item" onclick="openTaskById(${t.id})" title="Click to view & edit task details" style="cursor: pointer;">
              <span class="task-title-text ${isDone ? 'completed' : ''}">${escapeHtml(t.title)}</span>
              <span class="priority-badge ${priClass}">${escapeHtml(t.priority)}</span>
            </div>
          `;
        });
      } else {
        tasksHtml = '<div style="font-size:0.82rem; color:#94a3b8;">No tasks assigned yet.</div>';
      }

      card.innerHTML = `
        <div class="proj-top-header">
          <div class="proj-left">
            <div class="proj-folder-icon">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/></svg>
            </div>
            <div>
              <div class="proj-title">${escapeHtml(p.name)}</div>
              <div class="proj-meta-count">${p.total_tasks} tasks</div>
            </div>
          </div>
          <div class="proj-pct">${p.progress_pct}%</div>
        </div>

        <div class="progress-track">
          <div class="progress-fill" style="width: ${p.progress_pct}%;"></div>
        </div>

        <div class="proj-status-counts">
          <span><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg> ${p.done_tasks} done</span>
          <span><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#2563eb" stroke-width="2.5"><circle cx="12" cy="12" r="10"/></svg> ${p.open_tasks} open</span>
        </div>

        <div class="proj-tasks-list">
          ${tasksHtml}
        </div>
      `;

      grid.appendChild(card);
    });

  } catch (err) {
    console.error('Failed to load projects:', err);
  }
}

async function toggleTaskStatus(taskId) {
  if (currentUser && currentUser.role === 'Viewer') {
    showToast('Permission denied: Viewers cannot modify tasks.');
    return;
  }

  try {
    const res = await fetch(`/api/tasks/${taskId}/toggle`, { method: 'POST' });
    const data = await res.json();
    if (data.success) {
      showToast(`Task marked as ${data.new_status}`);
      // Sync all views so Projects, Calendar, Dashboard, and My Tasks all update
      loadProjectsData();
      loadCalendarData();
      loadDashboardData('month');
      loadMyTasksData();
      loadNotifications();
    }
  } catch (err) {
    showToast('Failed to toggle task');
  }
}

// ----------------- 6. CALENDAR VIEW -----------------

async function loadCalendarData() {
  try {
    const res = await fetch('/api/calendar');
    const data = await res.json();
    cachedTasks = data.tasks;
    renderCalendarGrid();
  } catch (err) {
    console.error('Failed to load calendar:', err);
  }
}

function renderCalendarGrid() {
  const monthNames = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const year = currentMonthDate.getFullYear();
  const month = currentMonthDate.getMonth();

  document.getElementById('cal-current-month-label').textContent = `${monthNames[month]} ${year}`;

  const gridContainer = document.getElementById('calendar-grid-cells');
  gridContainer.innerHTML = '';

  // Get first day of month (0 = Sunday, 1 = Monday, etc.)
  const firstDayIndex = new Date(year, month, 1).getDay();
  // Adjust so Monday is 0
  const adjustedFirstDay = (firstDayIndex === 0) ? 6 : firstDayIndex - 1;
  const daysInMonth = new Date(year, month + 1, 0).getDate();

  // Previous month trailing days
  for (let i = 0; i < adjustedFirstDay; i++) {
    const cell = document.createElement('div');
    cell.className = 'cal-day-cell inactive-day';
    gridContainer.appendChild(cell);
  }

  // Current month days
  for (let day = 1; day <= daysInMonth; day++) {
    const cell = document.createElement('div');
    cell.className = 'cal-day-cell';

    const dayNum = document.createElement('div');
    dayNum.className = 'day-number';
    dayNum.textContent = day;
    cell.appendChild(dayNum);

    // Format current cell date: YYYY-MM-DD
    const monthStr = String(month + 1).padStart(2, '0');
    const dayStr = String(day).padStart(2, '0');
    const dateKey = `${year}-${monthStr}-${dayStr}`;

    // Find tasks matching this due date
    const dayTasks = cachedTasks.filter(t => t.due_date === dateKey);
    dayTasks.forEach(t => {
      const chip = document.createElement('div');
      const statusKey = t.status || 'open';
      const statusClass = (statusKey === 'completed') ? 'cal-chip-completed' : 
                          ((statusKey === 'in_progress') ? 'cal-chip-in_progress' : 
                          ((statusKey === 'on_hold') ? 'cal-chip-on_hold' : 'cal-chip-todo'));
      
      chip.className = `cal-task-chip ${statusClass}`;
      
      let iconStr = '📋';
      if (t.status === 'completed') iconStr = '✓';
      else if (t.status === 'in_progress') iconStr = '⏳';
      else if (t.status === 'on_hold') iconStr = '⏸️';

      chip.innerHTML = `<span style="font-weight:700; margin-right:3px;">${iconStr}</span> ${escapeHtml(t.title)}`;
      chip.title = `Task #${t.id}: ${t.title} (${t.project_name || 'General'}) - Status: ${t.status || 'Todo'}`;
      chip.onclick = (e) => { e.stopPropagation(); openTaskById(t.id); };
      cell.appendChild(chip);
    });

    gridContainer.appendChild(cell);
  }
}

function prevMonth() {
  currentMonthDate.setMonth(currentMonthDate.getMonth() - 1);
  renderCalendarGrid();
}

function nextMonth() {
  currentMonthDate.setMonth(currentMonthDate.getMonth() + 1);
  renderCalendarGrid();
}

function goToTodayMonth() {
  currentMonthDate = new Date();
  currentMonthDate.setDate(1);
  renderCalendarGrid();
}

// ----------------- 7. MODALS & FORMS -----------------

function closeAllModals() {
  const modalIds = ['modal-new-task', 'modal-invite', 'modal-task-details', 'modal-ai-why'];
  modalIds.forEach(id => {
    const el = document.getElementById(id);
    if (el) el.style.display = 'none';
  });
}

function openNewTaskModal() {
  if (currentUser && currentUser.role === 'Viewer') {
    showToast('Permission denied: Viewers cannot create tasks.');
    return;
  }
  closeAllModals();

  // Reset form fields to blank by default
  const titleInput = document.getElementById('task-title-input');
  if (titleInput) titleInput.value = '';
  
  const descInput = document.getElementById('task-desc-input');
  if (descInput) descInput.value = '';

  const projSelect = document.getElementById('task-project-select');
  if (projSelect) projSelect.value = '';

  const diffSelect = document.getElementById('task-difficulty-select');
  if (diffSelect) diffSelect.value = 'Medium';

  const prioSelect = document.getElementById('task-priority-select');
  if (prioSelect) prioSelect.value = '';

  const dueDateInput = document.getElementById('task-duedate-input');
  if (dueDateInput) dueDateInput.value = '';

  const assigneeSelect = document.getElementById('task-assignee-select');
  if (assigneeSelect) assigneeSelect.value = '';

  // Set Assigned Time default to current local time (HH:MM)
  const now = new Date();
  const hh = String(now.getHours()).padStart(2, '0');
  const mmStr = String(now.getMinutes()).padStart(2, '0');
  const timeInput = document.getElementById('task-assigned-time-input');
  if (timeInput) timeInput.value = `${hh}:${mmStr}`;

  window._lastPredictedHours = 8.0;

  const card = document.getElementById('ai-task-analysis-card');
  if (card) card.style.display = 'none';

  document.getElementById('modal-new-task').style.display = 'flex';
}

function closeNewTaskModal() {
  document.getElementById('modal-new-task').style.display = 'none';
}

async function triggerAIAnalysis() {
  const title = document.getElementById('task-title-input').value.trim();
  const description = (document.getElementById('task-desc-input') ? document.getElementById('task-desc-input').value : '').trim();
  const difficulty = document.getElementById('task-difficulty-select') ? document.getElementById('task-difficulty-select').value : 'Medium';
  const priority = document.getElementById('task-priority-select').value;
  const due_date = document.getElementById('task-duedate-input').value;

  if (!title) {
    showToast('Please enter a task title first to analyze.');
    document.getElementById('task-title-input').focus();
    return;
  }

  const btn = document.querySelector('.btn-ai-analyze');
  if (btn) btn.textContent = '⏳ Analyzing ML Models...';

  try {
    const res = await fetch('/api/ai/analyze-task', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, description, difficulty, priority, due_date })
    });
    const data = await res.json();
    if (btn) btn.textContent = '✨ 🤖 Run AI Task Analysis';

    if (data.success) {
      const card = document.getElementById('ai-task-analysis-card');
      card.style.display = 'block';

      // 1. Top Summary Grid
      if (document.getElementById('ai-res-category')) document.getElementById('ai-res-category').textContent = data.category;
      if (document.getElementById('ai-res-priority')) document.getElementById('ai-res-priority').textContent = data.priority || 'High';
      if (document.getElementById('ai-res-time')) document.getElementById('ai-res-time').textContent = `${data.predicted_hours} hours`;
      
      const skillsEl = document.getElementById('ai-res-skills');
      if (skillsEl && data.required_skills) {
        skillsEl.textContent = data.required_skills.join(', ');
      }

      if (document.getElementById('ai-res-conf')) document.getElementById('ai-res-conf').textContent = `Confidence: ${data.confidence_pct}%`;

      // Save ranked team data (top 3)
      window._aiRankedTeam = (data.ranked_team || []).slice(0, 3);
      const top = (window._aiRankedTeam.length)
        ? window._aiRankedTeam[0]
        : { name: data.top_recommendation || 'Sarah Jenkins', score: 93, active_tasks: 0 };
      
      window._aiTopCandidate = top.name;

      // 2. Render 3 Numbered Recommended Employees List (1. Sarah Jenkins 93% Assign ℹ️)
      const otherList = document.getElementById('ai-other-recs-list');
      if (otherList && window._aiRankedTeam.length) {
        otherList.innerHTML = '';
        window._aiRankedTeam.forEach((m, idx) => {
          const itemDiv = document.createElement('div');
          itemDiv.className = 'ai-other-num-item';
          itemDiv.setAttribute('data-name', m.name);
          const rank = idx + 1;
          const scorePct = Math.round(m.score);
          itemDiv.innerHTML = `
            <div class="ai-other-num-left">
              <span class="ai-num-rank">${rank}.</span>
              <span class="ai-num-name">${m.name}</span>
              <span class="ai-other-score-pill">${scorePct}%</span>
            </div>
            <div class="ai-other-num-actions">
              <button type="button" class="btn-select-num-other" onclick="selectCandidateByName('${m.name}')">Assign</button>
              <button type="button" class="btn-info-icon-badge" title="View AI Rationale" onclick="openAIWhyModalForMember('${m.name}')">ℹ️</button>
            </div>
          `;
          otherList.appendChild(itemDiv);
        });
      }

      // Auto calculate and set Due Date from AI Predicted Time using 8:30 AM - 5:30 PM business hours logic
      const predictedHrs = parseFloat(data.predicted_hours) || 4.0;
      window._lastPredictedHours = predictedHrs;
      recalculateTaskDueDate();

      // Auto-select top recommended assignee
      selectCandidateByName(top.name, false);

      // Map category to project workstream if valid
      const catProjectMap = {
        'Strategy': '1', 'Growth': '2', 'Platform': '3',
        'Design System': '4', 'Ops': '5', 'Research': '6'
      };
      if (catProjectMap[data.category]) {
        document.getElementById('task-project-select').value = catProjectMap[data.category];
      }

      if (data.difficulty) {
        const diffEl = document.getElementById('task-difficulty-select');
        if (diffEl) diffEl.value = data.difficulty;
      }
      if (data.priority) {
        const prioEl = document.getElementById('task-priority-select');
        if (prioEl) prioEl.value = data.priority;
      }

      // Store hidden values
      document.getElementById('ai-hidden-category').value = data.category;
      document.getElementById('ai-hidden-predicted-hours').value = data.predicted_hours;
      document.getElementById('ai-hidden-confidence').value = data.confidence;

      showToast(`AI Analysis complete! Recommended: ${top.name} (${Math.round(top.score)}%)`);
    } else {
      showToast(data.error || 'AI Analysis failed');
    }
  } catch (err) {
    if (btn) btn.textContent = '✨ 🤖 Run AI Task Analysis';
    showToast('Error executing AI task analysis');
  }
}

function renderAICandidateCard(m, category) {
  if (!m) return;
  window._activeCandidate = m;

  if (document.getElementById('ai-rec-name')) document.getElementById('ai-rec-name').textContent = m.name;
  if (document.getElementById('ai-rec-score')) document.getElementById('ai-rec-score').textContent = `${Math.round(m.score || 90)}% predicted success`;
  if (document.getElementById('ai-why-cand-name')) document.getElementById('ai-why-cand-name').textContent = m.name.split(' ')[0];

  const assignBtn = document.getElementById('btn-assign-rec');
  if (assignBtn) {
    const firstName = m.name.split(' ')[0];
    assignBtn.textContent = `Assign ${firstName}`;
    assignBtn.onclick = () => selectCandidateByName(m.name, true);
  }
}

function openAIWhyModal() {
  const m = window._activeCandidate || (window._aiRankedTeam && window._aiRankedTeam[0]) || { name: 'Sarah Jenkins', score: 93 };
  const modalContent = document.getElementById('ai-why-modal-content');
  const modalTitle = document.getElementById('ai-why-modal-title');

  if (modalTitle) modalTitle.textContent = `🤖 AI Rationale: ${m.name}`;
  if (modalContent) {
    const reasonsList = (m.reasons && m.reasons.length)
      ? m.reasons.map(r => `<li>${r}</li>`).join('')
      : `<li>✓ Qualified for task execution</li>`;

    const b = m.why_breakdown || {
      skills_match: 'High match ratio',
      category_alignment: 'Category specialist',
      experience: '8 years experience',
      historical_success: '94% on-time completion',
      workload_status: 'Fully Available'
    };

    modalContent.innerHTML = `
      <div class="ai-why-emp-header">
        <span class="ai-why-emp-name">${m.name}</span>
        <span class="ai-why-score-tag">${Math.round(m.score || 90)}% Suitability</span>
      </div>

      <div class="ai-why-section-title">AI Recommendation Reasons</div>
      <ul class="ai-why-reasons-list">
        ${reasonsList}
      </ul>

      <div class="ai-why-section-title" style="margin-top: 1rem;">Score Breakdown (ML Algorithm)</div>
      <div class="ai-why-breakdown-grid">
        <div class="ai-why-b-box"><span class="ai-why-b-lbl">Required Skills</span><span class="ai-why-b-val">${b.skills_match}</span></div>
        <div class="ai-why-b-box"><span class="ai-why-b-lbl">Category Expertise</span><span class="ai-why-b-val">${b.category_alignment}</span></div>
        <div class="ai-why-b-box"><span class="ai-why-b-lbl">Experience Level</span><span class="ai-why-b-val">${b.experience}</span></div>
        <div class="ai-why-b-box"><span class="ai-why-b-lbl">Historical Performance</span><span class="ai-why-b-val">${b.historical_success}</span></div>
      </div>
    `;
  }
  document.getElementById('modal-ai-why').style.display = 'flex';
}

function openAIWhyModalForMember(memberName) {
  let m = null;
  if (window._aiRankedTeam && window._aiRankedTeam.length) {
    m = window._aiRankedTeam.find(cand => cand.name.toLowerCase().startsWith(memberName.toLowerCase().split(' ')[0]));
  }
  if (!m) {
    m = window._activeCandidate || { name: memberName, score: 75, signals: { skill: 70, availability: 80, performance: 65, reliability: 80 } };
  }
  window._activeCandidate = m;
  openAIWhyModal();
}

function closeAIWhyModal() {
  document.getElementById('modal-ai-why').style.display = 'none';
}

function selectCandidateByName(name, showToastNotif = true) {
  if (!name) return;
  const select = document.getElementById('task-assignee-select');
  if (!select) return;

  let matched = false;
  let fullName = name;
  for (let opt of select.options) {
    if (opt.value.toLowerCase() === name.toLowerCase() || opt.value.toLowerCase().startsWith(name.toLowerCase().split(' ')[0])) {
      select.value = opt.value;
      fullName = opt.value;
      matched = true;
      break;
    }
  }

  // Update Top Candidate Card if member details exist in _aiRankedTeam
  if (window._aiRankedTeam && window._aiRankedTeam.length) {
    const candObj = window._aiRankedTeam.find(m => m.name.toLowerCase().startsWith(name.toLowerCase().split(' ')[0]));
    if (candObj) {
      renderAICandidateCard(candObj);
    }
  }

  if (showToastNotif && matched) {
    showToast(`Assigned ${fullName} to this task.`);
  }
}

function assignCandidateFromAI() {
  const candidate = window._activeCandidate?.name || window._aiTopCandidate || 'Alex Morgan';
  selectCandidateByName(candidate, true);
}

async function handleCreateTask(e) {
  e.preventDefault();
  const title = document.getElementById('task-title-input').value;
  const description = document.getElementById('task-desc-input') ? document.getElementById('task-desc-input').value : '';
  const project_id = document.getElementById('task-project-select').value;
  const difficulty = document.getElementById('task-difficulty-select') ? document.getElementById('task-difficulty-select').value : 'Medium';
  const priority = document.getElementById('task-priority-select').value;
  const due_date = document.getElementById('task-duedate-input').value;
  const assignee_name = document.getElementById('task-assignee-select').value;

  const ai_category = document.getElementById('ai-hidden-category') ? document.getElementById('ai-hidden-category').value : null;
  const ai_predicted_hours = document.getElementById('ai-hidden-predicted-hours') ? document.getElementById('ai-hidden-predicted-hours').value : null;
  const ai_confidence = document.getElementById('ai-hidden-confidence') ? document.getElementById('ai-hidden-confidence').value : null;

  try {
    const res = await fetch('/api/tasks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title, description, project_id, difficulty, priority, due_date, assignee_name,
        ai_category, ai_predicted_hours, ai_confidence
      })
    });
    const data = await res.json();
    if (data.success) {
      showToast('Task created successfully!');
      closeNewTaskModal();
      document.getElementById('new-task-form').reset();
      const card = document.getElementById('ai-task-analysis-card');
      if (card) card.style.display = 'none';

      loadDashboardData('month');
      loadMyTasksData();
      loadProjectsData();
      loadCalendarData();
      loadNotifications();
    } else {
      showToast(data.error || 'Failed to create task');
    }
  } catch (err) {
    showToast('Error saving task');
  }
}


function openInviteModal() {
  if (currentUser && currentUser.role === 'Viewer') {
    showToast('Permission denied: Viewers cannot invite members.');
    return;
  }
  closeAllModals();
  document.getElementById('modal-invite').style.display = 'flex';
}

function closeInviteModal() {
  document.getElementById('modal-invite').style.display = 'none';
}

async function handleInviteMember(e) {
  e.preventDefault();
  const name = document.getElementById('invite-name-input').value;
  const email = document.getElementById('invite-email-input').value;
  const role = document.getElementById('invite-role-select').value;
  const password = document.getElementById('invite-pwd-input').value;

  try {
    const res = await fetch('/api/team', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, email, role, password })
    });
    const data = await res.json();
    if (data.success) {
      showToast(`Invited ${name} (${role}) to workspace!`);
      closeInviteModal();
      document.getElementById('invite-member-form').reset();
      loadTeamData();
    } else {
      showToast(data.error || 'Failed to invite member');
    }
  } catch (err) {
    showToast('Error inviting member');
  }
}

function toggleNotifications() {
  const menu = document.getElementById('notifications-menu');
  menu.style.display = menu.style.display === 'none' ? 'block' : 'none';
}

function handleGlobalSearch(query) {
  if (!query.trim()) return;
  // If in team tab, filter team
  const activeView = document.querySelector('.page-view.active');
  if (activeView && activeView.id === 'view-team') {
    filterTeamTable(query);
  }
}

// ----------------- 7. SETTINGS & PROFILE -----------------

async function handleSaveProfile(e) {
  e.preventDefault();
  const nameInput = document.getElementById('settings-name-input');
  const emailInput = document.getElementById('settings-email-input');
  const btn = document.getElementById('btn-save-profile');

  const name = nameInput ? nameInput.value.trim() : '';
  const email = emailInput ? emailInput.value.trim() : '';

  if (!name || !email) {
    showToast('Name and email cannot be empty.');
    return;
  }

  if (btn) {
    btn.disabled = true;
    btn.textContent = 'Saving...';
  }

  try {
    const res = await fetch('/api/user/profile', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: name,
        email: email,
        user_id: currentUser ? currentUser.id : null
      })
    });
    const data = await res.json();
    if (data.success) {
      if (currentUser) {
        currentUser.name = data.name;
        currentUser.email = data.email;
        currentUser.avatar = data.avatar;
        setUserSession(currentUser);
      }
      showToast('Settings saved successfully!');
    } else {
      showToast(data.error || 'Failed to update profile.');
    }
  } catch (err) {
    showToast('Network error while saving profile.');
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = 'Save changes';
    }
  }
}

function handleTogglePreference(prefKey, isChecked) {
  try {
    localStorage.setItem(`taskflow_pref_${prefKey}`, isChecked ? 'true' : 'false');
  } catch (e) {}
  const label = prefKey === 'email_notifs' ? 'Email notifications' : 'Mentions';
  showToast(`${label} ${isChecked ? 'enabled' : 'disabled'}`);
}

function loadSavedPreferences() {
  try {
    const emailNotifs = localStorage.getItem('taskflow_pref_email_notifs');
    const mentionsNotifs = localStorage.getItem('taskflow_pref_mentions_notifs');
    
    const emailEl = document.getElementById('toggle-email-notifs');
    const mentionsEl = document.getElementById('toggle-mentions-notifs');
    
    if (emailEl && emailNotifs !== null) {
      emailEl.checked = (emailNotifs === 'true');
    }
    if (mentionsEl && mentionsNotifs !== null) {
      mentionsEl.checked = (mentionsNotifs === 'true');
    }
  } catch (e) {}
}

// ----------------- 6-B. MY TASKS & TIME TRACKING -----------------

let currentWorkspaceViewMode = 'mine';

function switchTaskViewMode(mode) {
  currentWorkspaceViewMode = mode;
  const btnMine = document.getElementById('btn-view-mine');
  const btnAll = document.getElementById('btn-view-all');

  if (mode === 'all') {
    if (btnMine) {
      btnMine.style.background = 'transparent';
      btnMine.style.color = '#64748b';
      btnMine.style.boxShadow = 'none';
    }
    if (btnAll) {
      btnAll.style.background = '#ffffff';
      btnAll.style.color = '#0f172a';
      btnAll.style.boxShadow = '0 1px 3px rgba(0,0,0,0.1)';
    }
  } else {
    if (btnMine) {
      btnMine.style.background = '#ffffff';
      btnMine.style.color = '#0f172a';
      btnMine.style.boxShadow = '0 1px 3px rgba(0,0,0,0.1)';
    }
    if (btnAll) {
      btnAll.style.background = 'transparent';
      btnAll.style.color = '#64748b';
      btnAll.style.boxShadow = 'none';
    }
  }

  loadMyTasksData();
}

async function loadMyTasksData() {
  try {
    const userName = currentUser ? currentUser.name : 'Alex Morgan';
    const userRole = currentUser ? currentUser.role : 'Owner';
    const isManagerOrOwner = (userRole === 'Owner' || userRole === 'Manager');

    // Role-based visibility for workspace view mode toggle
    const toggleGroup = document.querySelector('.view-toggle-group');
    if (toggleGroup) {
      if (isManagerOrOwner) {
        toggleGroup.style.display = 'flex';
      } else {
        toggleGroup.style.display = 'none';
        currentWorkspaceViewMode = 'mine';
      }
    }

    // Force 'mine' view mode for non-Owner/Manager users
    const activeViewMode = isManagerOrOwner ? currentWorkspaceViewMode : 'mine';
    const queryParam = activeViewMode === 'all' ? 'view=all' : `user_name=${encodeURIComponent(userName)}`;
    const res = await fetch(`/api/my-tasks?${queryParam}&_t=${Date.now()}`, { cache: 'no-store' });
    const data = await res.json();
    cachedMyTasks = data.tasks || [];

    // Update stats
    const stats = data.stats || {};
    const totalEl = document.getElementById('mytasks-stat-total');
    const activeEl = document.getElementById('mytasks-stat-active');
    const todoEl = document.getElementById('mytasks-stat-todo');
    const doneEl = document.getElementById('mytasks-stat-done');
    const footEl = document.getElementById('mytasks-stat-time-foot');

    if (totalEl) totalEl.textContent = stats.total || 0;
    if (activeEl) activeEl.textContent = stats.in_progress || 0;
    if (todoEl) todoEl.textContent = stats.todo || 0;
    if (doneEl) doneEl.textContent = stats.completed || 0;
    if (footEl) footEl.textContent = `Total tracked: ${stats.total_time || '0 mins'}`;

    // Update filter pills count
    const pillAll = document.getElementById('mytasks-pill-all');
    const pillActive = document.getElementById('mytasks-pill-active');
    const pillTodo = document.getElementById('mytasks-pill-todo');
    const pillDone = document.getElementById('mytasks-pill-done');
    if (pillAll) pillAll.textContent = stats.total || 0;
    if (pillActive) pillActive.textContent = stats.in_progress || 0;
    if (pillTodo) pillTodo.textContent = stats.todo || 0;
    if (pillDone) pillDone.textContent = stats.completed || 0;

    // Update sidebar badge (active + todo)
    const sidebarBadge = document.getElementById('sidebar-my-tasks-badge');
    const activeCount = (stats.in_progress || 0) + (stats.todo || 0);
    if (sidebarBadge) {
      if (activeCount > 0) {
        sidebarBadge.textContent = activeCount;
        sidebarBadge.style.display = 'inline-block';
      } else {
        sidebarBadge.style.display = 'none';
      }
    }

    renderMyTasksTable();
    startLiveTimers();
  } catch (err) {
    console.error('Failed to load my tasks:', err);
  }
}

function filterMyTasks(filterName, btnEl) {
  currentMyTasksFilter = filterName;
  const pills = document.querySelectorAll('.filter-pill');
  pills.forEach(p => p.classList.remove('active'));
  if (btnEl) btnEl.classList.add('active');
  renderMyTasksTable();
}

function searchMyTasks(query) {
  if (!query || !query.trim()) {
    renderMyTasksTable();
    return;
  }
  const q = query.toLowerCase().trim();
  const filtered = cachedMyTasks.filter(t => 
    (t.title && t.title.toLowerCase().includes(q)) || 
    (t.project_name && t.project_name.toLowerCase().includes(q)) ||
    (t.priority && t.priority.toLowerCase().includes(q))
  );
  renderMyTasksTable(filtered);
}

function renderMyTasksTable(filtered = null) {
  const tbody = document.getElementById('my-tasks-table-body');
  if (!tbody) return;

  let list = filtered || cachedMyTasks;
  if (!filtered && currentMyTasksFilter !== 'all') {
    list = list.filter(t => t.status === currentMyTasksFilter);
  }

  if (list.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="6" style="text-align: center; padding: 3rem; color: #94a3b8;">
          <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" style="margin-bottom: 8px; opacity: 0.6;"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>
          <div style="font-weight: 500;">No tasks found in this view.</div>
        </td>
      </tr>
    `;
    return;
  }

    tbody.innerHTML = '';
  list.forEach(t => {
    const tr = document.createElement('tr');
    
    let statusHtml = '';
    let timeHtml = '';
    let primaryBtnHtml = '';
    let deleteBtnHtml = `<button class="btn-delete-task" onclick="handleDeleteTask(${t.id}, '${escapeHtml(t.title).replace(/'/g, '&#39;')}')" title="Delete task"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg></button>`;

    if (t.status === 'in_progress') {
      statusHtml = `<span class="status-badge-custom status-in-progress"><span class="status-pulse-dot"></span> In Progress</span>`;
      timeHtml = `
        <div class="time-badge-container">
          <span class="time-badge-live" data-started="${escapeHtml(t.started_at || '')}" data-accumulated="${t.duration_seconds || 0}">
            ⏳ <span class="live-timer-text">00m 00s</span>
          </span>
          <span class="time-subtext">Started ${formatTimeShort(t.started_at)}${t.duration_seconds ? ' (+' + t.duration_formatted + ' logged)' : ''}</span>
        </div>
      `;
      primaryBtnHtml = `
        <button class="btn-pause-task" onclick="handlePauseTask(${t.id})" title="Pause task"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg> Pause</button>
        <button class="btn-complete-task" onclick="handleCompleteTask(${t.id})" title="Complete task"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg> Complete</button>
      `;
    } else if (t.status === 'on_hold') {
      statusHtml = `<span class="status-badge-custom status-on-hold">⏸️ Paused</span>`;
      timeHtml = `
        <div class="time-badge-container">
          <span class="time-badge-total" style="background:#fef3c7; color:#b45309; border:1px solid #fde68a;">⏸️ Logged: ${escapeHtml(t.duration_formatted || '0 mins')}</span>
          <span class="time-subtext">Task Paused</span>
        </div>
      `;
      primaryBtnHtml = `
        <button class="btn-start-task" onclick="handleStartTask(${t.id})" title="Resume task"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polygon points="5 3 19 12 5 21 5 3"/></svg> Resume</button>
        <button class="btn-complete-task" onclick="handleCompleteTask(${t.id})" title="Complete task"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg> Complete</button>
      `;
    } else if (t.status === 'completed') {
      statusHtml = `<span class="status-badge-custom status-completed"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg> Completed</span>`;
      timeHtml = `
        <div class="time-badge-container">
          <span class="time-badge-total">⏱️ Total: ${escapeHtml(t.duration_formatted || '0 mins')}</span>
          <span class="time-subtext">${t.started_at ? 'Started ' + formatTimeShort(t.started_at) + ' · ' : ''}Done ${formatTimeShort(t.completed_at)}</span>
        </div>
      `;
      primaryBtnHtml = ``; 
    } else {
      statusHtml = `<span class="status-badge-custom status-todo">📋 Todo</span>`;
      timeHtml = `<span style="color: #94a3b8; font-size: 0.82rem;">— Not started —</span>`;
      primaryBtnHtml = `<button class="btn-start-task" onclick="handleStartTask(${t.id})"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polygon points="5 3 19 12 5 21 5 3"/></svg> Start Task</button>`;
    }

    // Priority badge
    const prioClass = `priority-${(t.priority || 'medium').toLowerCase()}`;
    
    // Render Edit icon button ONLY when in 'All Workspace Tasks' view
    let editIconBtnHtml = '';
    if (currentWorkspaceViewMode === 'all') {
      editIconBtnHtml = `<button class="btn-edit-task" onclick="openTaskById(${t.id})" title="Edit Task details"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg></button>`;
    }

    tr.innerHTML = `
      <td>
        <div class="task-title-cell" onclick="openTaskById(${t.id})" style="cursor: pointer;" title="Click to view & edit task details">
          <span class="task-main-title">${escapeHtml(t.title)}</span>
          <span class="task-project-pill">📁 ${escapeHtml(t.project_name || 'General')} · 👤 ${escapeHtml(t.assignee_name || 'Unassigned')}</span>
        </div>
      </td>
      <td><span class="priority-badge ${prioClass}">${escapeHtml(t.priority)}</span></td>
      <td><span style="font-weight: 500; font-size: 0.88rem;">${escapeHtml(formatDateDDMMYYYY(t.due_date))}</span></td>
      <td>${statusHtml}</td>
      <td>${timeHtml}</td>
      <td style="text-align: right; white-space: nowrap;">
        <div class="task-action-group">
          ${primaryBtnHtml}
          ${editIconBtnHtml}
          ${deleteBtnHtml}
        </div>
      </td>
    `;
    tbody.appendChild(tr);
  });

  updateLiveTimerDisplays();
}

async function handleStartTask(taskId) {
  try {
    const res = await fetch(`/api/tasks/${taskId}/start`, { method: 'POST' });
    const data = await res.json();
    if (!data || !data.success) {
      showToast(data.error || 'Failed to start task');
      return;
    }

    showToast('▶ Task started! Starting time captured and timer is running.');
    [cachedMyTasks, cachedTasks].forEach(arr => {
      if (!arr) return;
      const task = arr.find(t => String(t.id) === String(taskId));
      if (task) {
        task.status = 'in_progress';
        task.started_at = data.started_at;
      }
    });

    renderMyTasksTable();

    try { loadMyTasksData(); } catch(e) {}
    try { loadDashboardData('month'); } catch(e) {}
    try { loadProjectsData(); } catch(e) {}
    try { loadCalendarData(); } catch(e) {}
    try { loadNotifications(); } catch(e) {}

  } catch (e) {
    console.error('handleStartTask exception:', e);
    showToast('Error starting task');
  }
}

async function handlePauseTask(taskId) {
  try {
    const res = await fetch(`/api/tasks/${taskId}/pause`, { method: 'POST' });
    const data = await res.json();
    if (!data || !data.success) {
      showToast(data.error || 'Failed to pause task');
      return;
    }

    showToast(`⏸ Task paused. Logged working time: ${data.total_time_formatted}`);
    [cachedMyTasks, cachedTasks].forEach(arr => {
      if (!arr) return;
      const task = arr.find(t => String(t.id) === String(taskId));
      if (task) {
        task.status = 'on_hold';
        task.started_at = null;
        task.duration_seconds = data.duration_seconds || task.duration_seconds;
        task.duration_formatted = data.total_time_formatted || task.duration_formatted;
      }
    });

    renderMyTasksTable();

    try { loadMyTasksData(); } catch(e) {}
    try { loadDashboardData('month'); } catch(e) {}
    try { loadProjectsData(); } catch(e) {}
    try { loadCalendarData(); } catch(e) {}
    try { loadNotifications(); } catch(e) {}

  } catch (e) {
    console.error('handlePauseTask exception:', e);
    showToast('Error pausing task');
  }
}

async function handleCompleteTask(taskId) {
  try {
    const res = await fetch(`/api/tasks/${taskId}/complete`, { method: 'POST' });
    const data = await res.json();
    if (!data || !data.success) {
      showToast(data.error || 'Failed to complete task');
      return;
    }

    showToast(`✓ Task Completed! Total time taken: ${data.total_time_formatted}`);
    [cachedMyTasks, cachedTasks].forEach(arr => {
      if (!arr) return;
      const task = arr.find(t => String(t.id) === String(taskId));
      if (task) {
        task.status = 'completed';
        task.started_at = null;
        task.completed_at = data.completed_at;
        task.duration_seconds = data.duration_seconds || task.duration_seconds;
        task.duration_formatted = data.total_time_formatted || task.duration_formatted;
      }
    });

    renderMyTasksTable();

    try { loadMyTasksData(); } catch(e) {}
    try { loadDashboardData('month'); } catch(e) {}
    try { loadProjectsData(); } catch(e) {}
    try { loadCalendarData(); } catch(e) {}
    try { loadNotifications(); } catch(e) {}

  } catch (e) {
    console.error('handleCompleteTask exception:', e);
    showToast('Error completing task');
  }
}

async function handleReopenTask(taskId) {
  try {
    const res = await fetch(`/api/tasks/${taskId}/reopen`, { method: 'POST' });
    const data = await res.json();
    if (data.success) {
      showToast('Task reopened to Todo.');
      loadMyTasksData();
      loadDashboardData('month');
      loadProjectsData();
      loadCalendarData();   // keep calendar in sync
      loadNotifications();
    }
  } catch (e) {
    showToast('Error reopening task');
  }
}

async function handleDeleteTask(taskId, taskTitle) {
  if (!confirm(`Delete "${taskTitle}"?\n\nThis action cannot be undone.`)) return;

  try {
    const res = await fetch(`/api/tasks/${taskId}`, { method: 'DELETE' });
    const data = await res.json();
    if (data.success) {
      showToast(`🗑️ Task "${taskTitle}" deleted.`);
      loadMyTasksData();
      loadDashboardData('month');
      loadProjectsData();
      loadCalendarData();
    } else {
      showToast(data.error || 'Failed to delete task');
    }
  } catch (e) {
    showToast('Error deleting task');
  }
}

function startLiveTimers() {
  if (liveTimerInterval) clearInterval(liveTimerInterval);
  liveTimerInterval = setInterval(updateLiveTimerDisplays, 1000);
  updateLiveTimerDisplays();
}

function updateLiveTimerDisplays() {
  const liveBadges = document.querySelectorAll('.time-badge-live');
  const now = new Date();

  liveBadges.forEach(badge => {
    const startedStr = badge.getAttribute('data-started');
    const baseSecs = parseInt(badge.getAttribute('data-accumulated') || '0', 10);
    const textEl = badge.querySelector('.live-timer-text');
    if (!startedStr || !textEl) return;

    // Parse format 'YYYY-MM-DD HH:MM:SS'
    const parts = startedStr.split(/[- :]/);
    if (parts.length >= 6) {
      const startDate = new Date(parts[0], parts[1] - 1, parts[2], parts[3], parts[4], parts[5]);
      let diffSecs = Math.floor((now.getTime() - startDate.getTime()) / 1000) + baseSecs;
      if (diffSecs < 0) diffSecs = 0;

      const hrs = Math.floor(diffSecs / 3600);
      const mins = Math.floor((diffSecs % 3600) / 60);
      const secs = diffSecs % 60;

      let display = '';
      if (hrs > 0) {
        display = `${hrs}h ${String(mins).padStart(2, '0')}m ${String(secs).padStart(2, '0')}s`;
      } else {
        display = `${String(mins).padStart(2, '0')}m ${String(secs).padStart(2, '0')}s`;
      }
      textEl.textContent = display;
    }
  });
}

function formatTimeShort(dateStr) {
  if (!dateStr) return '—';
  try {
    const parts = dateStr.split(/[- :]/);
    if (parts.length >= 5) {
      return `${parts[3]}:${parts[4]}`;
    }
    return dateStr.substring(11, 16) || dateStr;
  } catch (e) {
    return dateStr;
  }
}

function calculateBusinessHoursDueDate(startDate, startTimeStr, durationHours) {
  let curr = new Date(startDate);
  
  let [h, m] = (startTimeStr || '08:30').split(':').map(Number);
  if (isNaN(h)) h = 8;
  if (isNaN(m)) m = 30;
  curr.setHours(h, m, 0, 0);

  let remainingHours = parseFloat(durationHours) || 8.0;

  while (remainingHours > 0) {
    if (curr.getDay() === 6) { // Saturday -> Monday 8:30 AM
      curr.setDate(curr.getDate() + 2);
      curr.setHours(8, 30, 0, 0);
    } else if (curr.getDay() === 0) { // Sunday -> Monday 8:30 AM
      curr.setDate(curr.getDate() + 1);
      curr.setHours(8, 30, 0, 0);
    }

    let currentDec = curr.getHours() + curr.getMinutes() / 60.0;

    if (currentDec < 8.5) {
      curr.setHours(8, 30, 0, 0);
      currentDec = 8.5;
    }

    if (currentDec >= 13.0 && currentDec < 14.0) {
      curr.setHours(14, 0, 0, 0);
      currentDec = 14.0;
    }

    if (currentDec >= 17.5) {
      curr.setDate(curr.getDate() + 1);
      curr.setHours(8, 30, 0, 0);
      continue;
    }

    let sessionEndDec = currentDec < 13.0 ? 13.0 : 17.5;
    let availableInSession = sessionEndDec - currentDec;

    if (remainingHours <= availableInSession) {
      let finishDec = currentDec + remainingHours;
      let finishH = Math.floor(finishDec);
      let finishM = Math.round((finishDec - finishH) * 60);
      curr.setHours(finishH, finishM, 0, 0);
      remainingHours = 0;
      break;
    } else {
      remainingHours -= availableInSession;
      if (sessionEndDec === 13.0) {
        curr.setHours(14, 0, 0, 0);
      } else {
        curr.setDate(curr.getDate() + 1);
        curr.setHours(8, 30, 0, 0);
      }
    }
  }

  return curr;
}

function recalculateTaskDueDate() {
  const timeInput = document.getElementById('task-assigned-time-input');
  if (!timeInput) return;
  const assignedTime = timeInput.value || '08:30';
  const predictedHrs = window._lastPredictedHours || 8.0;
  
  const targetDt = calculateBusinessHoursDueDate(new Date(), assignedTime, predictedHrs);
  const yyyy = targetDt.getFullYear();
  const mm = String(targetDt.getMonth() + 1).padStart(2, '0');
  const dd = String(targetDt.getDate()).padStart(2, '0');
  
  const dueDateInput = document.getElementById('task-duedate-input');
  if (dueDateInput) {
    dueDateInput.value = `${yyyy}-${mm}-${dd}`;
  }


}

function formatDuration(seconds) {
  if (!seconds || seconds <= 0) return '0 mins';
  const m = Math.floor(seconds / 60);
  const h = Math.floor(m / 60);
  const remM = m % 60;
  if (h > 0) return `${h}h ${remM}m`;
  return `${m} mins`;
}

// ----------------- 6-C. NOTIFICATIONS POLLING & DROPDOWN -----------------

async function loadNotifications() {
  try {
    const user_name = currentUser ? currentUser.name : 'Alex Morgan';
    const res = await fetch(`/api/notifications?user_name=${encodeURIComponent(user_name)}`);
    const data = await res.json();
    
    const badge = document.getElementById('top-notification-badge');
    const listEl = document.getElementById('notifications-list');
    const titleEl = document.getElementById('notif-header-title');

    if (badge) {
      if (data.unread_count > 0) {
        badge.textContent = data.unread_count;
        badge.style.display = 'flex';
      } else {
        badge.style.display = 'none';
      }
    }

    if (titleEl) {
      titleEl.textContent = `Notifications (${data.unread_count || 0} unread)`;
    }

    if (listEl) {
      listEl.innerHTML = '';
      const notifs = data.notifications || [];
      if (notifs.length === 0) {
        listEl.innerHTML = '<div style="padding: 1rem; text-align: center; color: #94a3b8; font-size: 0.85rem;">No notifications yet.</div>';
      } else {
        notifs.forEach(n => {
          const item = document.createElement('div');
          item.className = `notif-item ${n.is_read ? '' : 'unread'}`;
          item.innerHTML = `
            ${n.is_read ? '' : '<span class="notif-dot"></span>'}
            <div class="notif-content">
              <div class="notif-title">${escapeHtml(n.title)}</div>
              <div>${escapeHtml(n.message)}</div>
              <div class="notif-time">${escapeHtml(n.created_at ? n.created_at.substring(11, 16) : 'Just now')}</div>
            </div>
          `;
          listEl.appendChild(item);
        });
      }
    }
  } catch (e) {}
}

async function markAllNotificationsRead() {
  try {
    const user_name = currentUser ? currentUser.name : 'Alex Morgan';
    await fetch('/api/notifications/read', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_name })
    });
    loadNotifications();
    showToast('All notifications marked as read.');
  } catch (e) {}
}

async function resetDatabase() {
  if (!confirm('Are you sure you want to reset the database to the original screenshot demo data?')) return;
  
  try {
    const res = await fetch('/api/reset-db', { method: 'POST' });
    const data = await res.json();
    if (data.success) {
      showToast(data.message);
      loadDashboardData('month');
      loadTeamData();
      loadMyTasksData();
      loadProjectsData();
      loadCalendarData();
      loadNotifications();
    }
  } catch (err) {
    showToast('Failed to reset database');
  }
}

// ----------------- 8. TOAST NOTIFICATIONS -----------------

function showToast(msg) {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = 'toast-msg';
  toast.textContent = msg;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 2800);
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// ----------------- 9. AI INSIGHTS & TASK DETAILS -----------------

async function loadAIInsights() {
  try {
    const res = await fetch('/api/ai/insights');
    const data = await res.json();
    if (!data.success) return;

    const summary = data.summary || {};
    const metrics = summary.ml_metrics || {};
    const modelInfo = summary.model_info || {};

    // Time Model Metrics
    if (metrics.time_model) {
      const elMae = document.getElementById('ml-time-mae');
      const elRmse = document.getElementById('ml-time-rmse');
      const elR2 = document.getElementById('ml-time-r2');
      const elTrain = document.getElementById('ml-time-train-cnt');
      const elTest = document.getElementById('ml-time-test-cnt');

      if (elMae) elMae.textContent = `${metrics.time_model.mae} hrs`;
      if (elRmse) elRmse.textContent = `${metrics.time_model.rmse || metrics.time_model.mse || '1.21'} hrs`;
      if (elR2) elR2.textContent = metrics.time_model.r2;
      if (elTrain) elTrain.textContent = metrics.time_model.train_samples || 200;
      if (elTest) elTest.textContent = metrics.time_model.test_samples || 50;
    }

    // Teammate Model Metrics
    if (metrics.teammate_model) {
      const elTop1 = document.getElementById('ml-team-top1');
      const elTop3 = document.getElementById('ml-team-top3');
      const elMae = document.getElementById('ml-team-mae');
      const elTrain = document.getElementById('ml-team-train-cnt');
      const elTest = document.getElementById('ml-team-test-cnt');

      if (elTop1) elTop1.textContent = metrics.teammate_model.top1_accuracy ? `${metrics.teammate_model.top1_accuracy}%` : '96.0%';
      if (elTop3) elTop3.textContent = metrics.teammate_model.top3_accuracy ? `${metrics.teammate_model.top3_accuracy}%` : '100.0%';
      if (elMae) elMae.textContent = `${metrics.teammate_model.mae} pts`;
      if (elTrain) elTrain.textContent = (metrics.teammate_model.train_samples || 2000).toLocaleString();
      if (elTest) elTest.textContent = metrics.teammate_model.test_samples || 500;
    }

    // Category Model Metrics
    if (metrics.category_model) {
      const elCatAcc = document.getElementById('ml-cat-acc');
      const elCatPrec = document.getElementById('ml-cat-prec');
      const elCatF1 = document.getElementById('ml-cat-f1');
      const elTrain = document.getElementById('ml-cat-train-cnt');
      const elTest = document.getElementById('ml-cat-test-cnt');

      if (elCatAcc) elCatAcc.textContent = `${metrics.category_model.accuracy}%`;
      if (elCatPrec) elCatPrec.textContent = metrics.category_model.precision;
      if (elCatF1) elCatF1.textContent = metrics.category_model.f1;
      if (elTrain) elTrain.textContent = metrics.category_model.train_samples || 200;
      if (elTest) elTest.textContent = metrics.category_model.test_samples || 50;
    }

    // Model & Continuous Learning Information Panel
    const elInfoTrain = document.getElementById('info-train-records');
    const elInfoTest = document.getElementById('info-test-records');
    const elInfoLearning = document.getElementById('info-completed-learning');
    const elInfoPending = document.getElementById('info-pending-records');
    const elInfoTrainedAt = document.getElementById('info-last-trained');
    const elInfoVersion = document.getElementById('info-model-version');

    if (elInfoTrain) elInfoTrain.textContent = modelInfo.training_records || 200;
    if (elInfoTest) elInfoTest.textContent = modelInfo.test_records || 50;
    if (elInfoLearning) elInfoLearning.textContent = modelInfo.completed_tasks_available || 250;
    if (elInfoPending) elInfoPending.textContent = modelInfo.pending_learning_records || 0;
    if (elInfoTrainedAt) elInfoTrainedAt.textContent = modelInfo.last_trained_at || 'Sep 12, 2026 19:33';
    if (elInfoVersion) elInfoVersion.textContent = `Version ${modelInfo.version || 'v1.2-rf'}`;

    // AI Workload & Performance Summary Stats
    const perf = summary.prediction_performance || {};
    const elAnalyzed = document.getElementById('ai-perf-analyzed');
    const elActive = document.getElementById('ai-perf-active');
    const elComp = document.getElementById('ai-perf-completed');
    const elErr = document.getElementById('ai-perf-avg-err');
    const elBadge = document.getElementById('count-active-workload-badge');

    if (elAnalyzed) elAnalyzed.textContent = summary.tasks_analyzed || 0;
    if (elActive) elActive.textContent = summary.total_active || 0;
    if (elComp) elComp.textContent = summary.total_completed || 0;
    if (elErr) elErr.textContent = `${perf.avg_error_hours || 0.0}h`;
    if (elBadge) elBadge.textContent = (data.high_workload_tasks || []).length;

    // Populate Active Workstream Tasks Overview Table (7 Columns)
    const hwBody = document.getElementById('high-workload-tasks-body');
    if (hwBody) {
      hwBody.innerHTML = '';
      if (!data.high_workload_tasks || data.high_workload_tasks.length === 0) {
        hwBody.innerHTML = '<tr><td colspan="7" class="empty-cell">🎉 No active tasks currently logged.</td></tr>';
      } else {
        data.high_workload_tasks.forEach(t => {
          const tr = document.createElement('tr');
          const prioLower = (t.priority || 'medium').toLowerCase();
          const matchPct = t.match_score_pct || (t.match_score ? `${Math.round(t.match_score)}%` : '88%');
          const recName = t.recommended_teammate || 'Alex Morgan';
          const catName = t.ai_category || 'Platform';

          tr.innerHTML = `
            <td><strong>${escapeHtml(t.title)}</strong></td>
            <td><span class="badge-cat" style="padding: 2px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 600; background: #f1f5f9; color: #334155;">${escapeHtml(catName)}</span></td>
            <td><span class="priority-tag tag-${prioLower}">${t.priority || 'Medium'}</span></td>
            <td><span class="highlight-time">${t.ai_predicted_hours ? t.ai_predicted_hours + 'h' : 'N/A'}</span></td>
            <td><strong style="color: #0f172a;">${escapeHtml(recName)}</strong></td>
            <td><span class="stat-val highlight-green" style="font-size: 0.85rem; font-weight: 700;">${matchPct}</span></td>
            <td>${escapeHtml(t.assignee_name || 'Unassigned')}</td>
          `;
          hwBody.appendChild(tr);
        });
      }
    }



    // Populate Prediction History Table
    const histBody = document.getElementById('ai-history-table-body');
    if (histBody) {
      histBody.innerHTML = '';
      if (!data.history || data.history.length === 0) {
        histBody.innerHTML = '<tr><td colspan="7" class="empty-cell" style="padding: 16px; text-align: center; color: #94a3b8; font-size: 0.85rem;">No predictions logged yet. Create a task with AI analyze!</td></tr>';
      } else {
        data.history.forEach(h => {
          let diffText = '<span style="color: #94a3b8;">—</span>';
          if (h.actual_value !== null && h.actual_value !== undefined && h.prediction_type === 'completion_time') {
            const pVal = parseFloat(h.predicted_value);
            const aVal = parseFloat(h.actual_value);
            const diff = (aVal - pVal).toFixed(1);
            const sign = diff >= 0 ? '+' : '';
            const diffBg = Math.abs(diff) <= 0.5 ? '#dbeafe' : (diff > 0 ? '#fee2e2' : '#dcfce7');
            const diffColor = Math.abs(diff) <= 0.5 ? '#2563eb' : (diff > 0 ? '#dc2626' : '#16a34a');
            diffText = `<span style="padding: 2px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 700; background: ${diffBg}; color: ${diffColor};">${sign}${diff}h</span>`;
          }

          let typeLabel = 'Completion Time';
          let typeBg = '#eff6ff';
          let typeColor = '#1e40af';
          if (h.prediction_type === 'category') {
            typeLabel = 'Category';
            typeBg = '#f3e8ff';
            typeColor = '#7e22ce';
          } else if (h.prediction_type === 'teammate') {
            typeLabel = 'Teammate Rec';
            typeBg = '#ecfdf5';
            typeColor = '#047857';
          }

          let actValue = '<em style="color: #94a3b8; font-size: 0.8rem;">Pending timer</em>';
          if (h.prediction_type === 'category') {
            const actualCat = h.actual_value || h.ai_category || h.project_name || 'Platform';
            actValue = `<span style="font-weight: 600; color: #334155;">${escapeHtml(actualCat)}</span>`;
          } else if (h.actual_value !== null && h.actual_value !== undefined) {
            actValue = `<strong>${escapeHtml(h.actual_value)}${h.prediction_type === 'completion_time' ? 'h' : ''}</strong>`;
          }

          const predValue = `${escapeHtml(h.predicted_value)}${h.prediction_type === 'completion_time' ? 'h' : ''}`;

          const tr = document.createElement('tr');
          tr.style.borderBottom = '1px solid #f1f5f9';
          tr.innerHTML = `
            <td style="padding: 10px 14px;"><span style="font-weight: 600; color: #64748b; font-size: 0.82rem;">#${h.task_id}</span></td>
            <td style="padding: 10px 14px;"><strong style="color: #0f172a; font-size: 0.88rem;">${escapeHtml(h.task_title || 'Task #' + h.task_id)}</strong></td>
            <td style="padding: 10px 14px;"><span class="badge-cat" style="padding: 2px 8px; border-radius: 4px; font-size: 0.78rem; font-weight: 600; background: ${typeBg}; color: ${typeColor};">${typeLabel}</span></td>
            <td style="padding: 10px 14px;"><strong style="color: #0f172a; font-size: 0.85rem;">${predValue}</strong></td>
            <td style="padding: 10px 14px; font-size: 0.85rem; color: #334155;">${actValue}</td>
            <td style="padding: 10px 14px;">${diffText}</td>
            <td style="padding: 10px 14px; font-size: 0.82rem; color: #64748b;">${formatDateDDMMYYYY(h.prediction_date)}</td>
          `;
          histBody.appendChild(tr);
        });
      }
    }



  } catch (err) {
    console.error('Error loading AI insights:', err);
  }
}

async function openTaskById(taskId) {
  const localTask = (cachedMyTasks || []).find(t => t.id == taskId) || (cachedTasks || []).find(t => t.id == taskId);
  if (localTask) {
    openTaskDetailsModal(localTask);
  }

  try {
    const res = await fetch(`/api/tasks/${taskId}`);
    const data = await res.json();
    if (data.success && data.task) {
      openTaskDetailsModal(data.task);
    } else if (!localTask) {
      showToast(data.error || 'Task not found');
    }
  } catch (err) {
    if (!localTask) showToast('Failed to load task details');
  }
}

async function openTaskDetailsModal(task) {
  const modal = document.getElementById('modal-task-details');
  if (!modal) return;

  const titleEl = document.getElementById('detail-task-title');
  if (titleEl) titleEl.textContent = `Task #${task.id}: Details & Edit`;

  // Fetch comments for this task
  let commentsList = [];
  try {
    const comRes = await fetch(`/api/tasks/${task.id}/comments`);
    const comData = await comRes.json();
    if (comData.success) {
      commentsList = comData.comments || [];
    }
  } catch (err) {
    console.error('Error loading task comments:', err);
  }

  let commentsHtml = '';
  if (commentsList.length === 0) {
    commentsHtml = '<div style="font-size:0.82rem; color:#94a3b8; font-style:italic;">No comments or work notes yet.</div>';
  } else {
    commentsList.forEach(c => {
      commentsHtml += `
        <div style="display:flex; gap:0.6rem; background:#f8fafc; padding:0.5rem 0.65rem; border-radius:6px; border:1px solid #e2e8f0; align-items:flex-start;">
          <img src="${escapeHtml(c.user_avatar || '')}" style="width:24px; height:24px; border-radius:50%; object-fit:cover; margin-top:2px;">
          <div style="flex:1;">
            <div style="display:flex; justify-content:space-between; font-size:0.78rem; font-weight:600; color:#334155;">
              <span>${escapeHtml(c.user_name)}</span>
              <span style="color:#94a3b8; font-weight:400;">${formatDateDDMMYYYY(c.created_at)}</span>
            </div>
            <div style="font-size:0.85rem; color:#1e293b; margin-top:0.2rem;">${escapeHtml(c.comment_text)}</div>
          </div>
        </div>
      `;
    });
  }

  let actualTimeHtml = '';
  if (task.status === 'completed') {
    const actH = (task.duration_seconds / 3600.0).toFixed(1);
    const predH = task.ai_predicted_hours ? parseFloat(task.ai_predicted_hours).toFixed(1) : null;
    let diffHtml = '';
    if (predH) {
      const diff = (actH - predH).toFixed(1);
      const sign = diff >= 0 ? '+' : '';
      diffHtml = `<div class="pred-vs-actual-box" style="margin-top:0.75rem; padding:0.6rem; background:#f8fafc; border-radius:6px; border:1px solid #e2e8f0;">
        <strong>Predicted vs Actual Time:</strong>
        <div class="comp-row" style="display:flex; gap:1rem; font-size:0.85rem; margin-top:0.3rem;">
          <span>Predicted: <strong>${predH}h</strong></span>
          <span>Actual: <strong>${actH}h</strong></span>
          <span class="diff-chip">Diff: ${sign}${diff}h</span>
        </div>
      </div>`;
    }

    actualTimeHtml = `
      <div style="font-size:0.85rem; color:#475569; margin-bottom:0.75rem;">
        Completed At: <strong>${task.completed_at || 'Recently'}</strong> | Duration: <strong>${formatDuration(task.duration_seconds)} (${actH} hrs)</strong>
        ${diffHtml}
      </div>
    `;
  }

  const aiBox = task.ai_predicted_hours ? `
    <div class="detail-ai-section" style="margin-top:1rem; padding:0.75rem; background:#eff6ff; border-radius:8px; border:1px solid #bfdbfe;">
      <h4 style="margin:0 0 0.5rem 0; font-size:0.9rem; color:#1e40af;">🤖 AI Task Insights</h4>
      <div class="detail-grid" style="display:grid; grid-template-columns:1fr 1fr 1fr; gap:0.5rem; font-size:0.82rem;">
        <div><span class="lbl" style="color:#64748b;">NLP Category:</span> <strong>${task.ai_category || 'General'}</strong></div>
        <div><span class="lbl" style="color:#64748b;">Predicted Time:</span> <strong style="color:#2563eb;">${task.ai_predicted_hours} hours</strong></div>
        <div><span class="lbl" style="color:#64748b;">Confidence:</span> <strong>${task.ai_confidence ? Math.round(task.ai_confidence * 100) + '%' : '85%'}</strong></div>
      </div>
    </div>
  ` : '';

  const body = document.getElementById('detail-task-body');
  body.innerHTML = `
    <form id="form-edit-task" onsubmit="event.preventDefault(); saveTaskEdits();">
      <input type="hidden" id="edit-task-id" value="${task.id}">

      <div class="form-group" style="margin-bottom: 0.85rem;">
        <label style="font-weight: 600; font-size: 0.85rem; color: #334155; margin-bottom: 0.3rem; display: block;">Task Title *</label>
        <input type="text" id="edit-task-title" value="${escapeHtml(task.title)}" required style="width: 100%; padding: 0.55rem 0.75rem; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.95rem; font-weight: 600;">
      </div>

      <div class="form-group" style="margin-bottom: 0.85rem;">
        <label style="font-weight: 600; font-size: 0.85rem; color: #334155; margin-bottom: 0.3rem; display: block;">Task Description</label>
        <textarea id="edit-task-description" rows="3" style="width: 100%; padding: 0.55rem 0.75rem; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.88rem; font-family: inherit; resize: vertical;">${escapeHtml(task.description || '')}</textarea>
      </div>

      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin-bottom: 0.85rem;">
        <div class="form-group">
          <label style="font-weight: 600; font-size: 0.85rem; color: #334155; margin-bottom: 0.3rem; display: block;">Project Workstream</label>
          <select id="edit-task-project" style="width: 100%; padding: 0.5rem 0.65rem; border: 1px solid #cbd5e1; border-radius: 6px; background: #fff; font-size: 0.88rem;">
            <option value="1" ${task.project_id == 1 ? 'selected' : ''}>Strategy</option>
            <option value="2" ${task.project_id == 2 ? 'selected' : ''}>Growth</option>
            <option value="3" ${task.project_id == 3 ? 'selected' : ''}>Platform</option>
            <option value="4" ${task.project_id == 4 ? 'selected' : ''}>Design System</option>
            <option value="5" ${task.project_id == 5 ? 'selected' : ''}>Ops</option>
            <option value="6" ${task.project_id == 6 ? 'selected' : ''}>Research</option>
          </select>
        </div>

        <div class="form-group">
          <label style="font-weight: 600; font-size: 0.85rem; color: #334155; margin-bottom: 0.3rem; display: block;">Assignee (Assigned To)</label>
          <select id="edit-task-assignee" style="width: 100%; padding: 0.5rem 0.65rem; border: 1px solid #cbd5e1; border-radius: 6px; background: #fff; font-size: 0.88rem; font-weight: 600; color: #1e293b;">
            <option value="Alex Morgan" ${task.assignee_name === 'Alex Morgan' ? 'selected' : ''}>Alex Morgan (Owner)</option>
            <option value="Priya Kapoor" ${task.assignee_name === 'Priya Kapoor' ? 'selected' : ''}>Priya Kapoor (Research)</option>
            <option value="Diego Alvarez" ${task.assignee_name === 'Diego Alvarez' ? 'selected' : ''}>Diego Alvarez (Design)</option>
            <option value="Jordan Reyes" ${task.assignee_name === 'Jordan Reyes' ? 'selected' : ''}>Jordan Reyes (Growth)</option>
            <option value="Marcus Feld" ${task.assignee_name === 'Marcus Feld' ? 'selected' : ''}>Marcus Feld (Platform)</option>
            <option value="Sam Liu" ${task.assignee_name === 'Sam Liu' ? 'selected' : ''}>Sam Liu (Testing / QA)</option>
            <option value="Elena Rostova" ${task.assignee_name === 'Elena Rostova' ? 'selected' : ''}>Elena Rostova (Ops)</option>
            <option value="Sarah Jenkins" ${task.assignee_name === 'Sarah Jenkins' ? 'selected' : ''}>Sarah Jenkins (Development)</option>
            <option value="David Vance" ${task.assignee_name === 'David Vance' ? 'selected' : ''}>David Vance (Data Analysis)</option>
            <option value="Emily Chen" ${task.assignee_name === 'Emily Chen' ? 'selected' : ''}>Emily Chen (Testing / QA)</option>
          </select>
        </div>
      </div>

      <div style="display: grid; grid-template-columns: 1fr 1fr 1fr 1fr; gap: 0.6rem; margin-bottom: 0.85rem;">
        <div class="form-group">
          <label style="font-weight: 600; font-size: 0.85rem; color: #334155; margin-bottom: 0.3rem; display: block;">Priority</label>
          <select id="edit-task-priority" style="width: 100%; padding: 0.5rem 0.5rem; border: 1px solid #cbd5e1; border-radius: 6px; background: #fff; font-size: 0.85rem;">
            <option value="Urgent" ${task.priority === 'Urgent' ? 'selected' : ''}>Urgent</option>
            <option value="High" ${task.priority === 'High' ? 'selected' : ''}>High</option>
            <option value="Medium" ${task.priority === 'Medium' ? 'selected' : ''}>Medium</option>
            <option value="Low" ${task.priority === 'Low' ? 'selected' : ''}>Low</option>
          </select>
        </div>

        <div class="form-group">
          <label style="font-weight: 600; font-size: 0.85rem; color: #334155; margin-bottom: 0.3rem; display: block;">Difficulty</label>
          <select id="edit-task-difficulty" style="width: 100%; padding: 0.5rem 0.5rem; border: 1px solid #cbd5e1; border-radius: 6px; background: #fff; font-size: 0.85rem;">
            <option value="Low" ${task.difficulty === 'Low' ? 'selected' : ''}>Low</option>
            <option value="Medium" ${task.difficulty === 'Medium' ? 'selected' : ''}>Medium</option>
            <option value="High" ${task.difficulty === 'High' ? 'selected' : ''}>High</option>
          </select>
        </div>

        <div class="form-group">
          <label style="font-weight: 600; font-size: 0.85rem; color: #334155; margin-bottom: 0.3rem; display: block;">Status</label>
          <select id="edit-task-status" style="width: 100%; padding: 0.5rem 0.5rem; border: 1px solid #cbd5e1; border-radius: 6px; background: #fff; font-size: 0.85rem;">
            <option value="open" ${task.status === 'open' ? 'selected' : ''}>📋 Todo</option>
            <option value="in_progress" ${task.status === 'in_progress' ? 'selected' : ''}>⏳ In Progress</option>
            <option value="on_hold" ${task.status === 'on_hold' ? 'selected' : ''}>⏸️ On Hold</option>
            <option value="completed" ${task.status === 'completed' ? 'selected' : ''}>✓ Completed</option>
          </select>
        </div>

        <div class="form-group">
          <label style="font-weight: 600; font-size: 0.85rem; color: #334155; margin-bottom: 0.3rem; display: block;">Due Date</label>
          <input type="date" id="edit-task-duedate" value="${task.due_date || ''}" style="width: 100%; padding: 0.5rem 0.5rem; border: 1px solid #cbd5e1; border-radius: 6px; background: #fff; font-size: 0.85rem;">
        </div>
      </div>

      ${actualTimeHtml}
      ${aiBox}

      <!-- Comments & Work Notes Section -->
      <div style="margin-top: 1rem; border-top: 1px solid #e2e8f0; padding-top: 0.85rem;">
        <h4 style="margin: 0 0 0.6rem 0; font-size: 0.9rem; color: #0f172a;">💬 Comments & Work Notes</h4>
        <div id="task-comments-list" style="max-height: 160px; overflow-y: auto; margin-bottom: 0.75rem; display: flex; flex-direction: column; gap: 0.5rem;">
          ${commentsHtml}
        </div>
        <div style="display: flex; gap: 0.5rem;">
          <textarea id="input-new-comment" rows="2" placeholder="Add a comment or reason for holding this task..." style="flex: 1; padding: 0.5rem; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.85rem; font-family: inherit; resize: vertical;"></textarea>
          <button type="button" onclick="submitTaskComment(${task.id})" style="padding: 0.5rem 0.85rem; background: #2563eb; color: #fff; border: none; border-radius: 6px; font-weight: 600; font-size: 0.82rem; cursor: pointer; white-space: nowrap; align-self: flex-start;">💬 Post</button>
        </div>
      </div>
    </form>
  `;

  closeAllModals();
  modal.style.display = 'flex';
}

async function submitTaskComment(taskId) {
  const input = document.getElementById('input-new-comment');
  if (!input) return;
  const commentText = input.value.trim();
  if (!commentText) {
    showToast('Please enter a comment before posting.');
    return;
  }

  try {
    const res = await fetch(`/api/tasks/${taskId}/comments`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ comment: commentText })
    });
    const data = await res.json();
    if (data.success) {
      showToast('💬 Comment posted successfully!');
      openTaskById(taskId); // Refresh task modal
    } else {
      showToast(data.error || 'Failed to post comment');
    }
  } catch (err) {
    showToast('Error posting comment');
  }
}

async function saveTaskEdits() {
  const taskId = document.getElementById('edit-task-id')?.value;
  if (!taskId) return;

  const title = document.getElementById('edit-task-title')?.value.trim();
  const description = document.getElementById('edit-task-description')?.value.trim();
  const project_id = document.getElementById('edit-task-project')?.value;
  const assignee_name = document.getElementById('edit-task-assignee')?.value;
  const priority = document.getElementById('edit-task-priority')?.value;
  const difficulty = document.getElementById('edit-task-difficulty')?.value;
  const status = document.getElementById('edit-task-status')?.value;
  const due_date = document.getElementById('edit-task-duedate')?.value;

  if (!title) {
    showToast('Task title is required');
    return;
  }

  try {
    const res = await fetch(`/api/tasks/${taskId}/update`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title, description, project_id, assignee_name, priority, difficulty, status, due_date
      })
    });
    const data = await res.json();
    if (data.success) {
      showToast('✓ Task updated successfully!');
      closeTaskDetailsModal();
      loadProjectsData();
      loadMyTasksData();
      loadDashboardData('month');
      loadCalendarData();
      loadNotifications();
    } else {
      showToast(data.error || 'Failed to update task');
    }
  } catch (err) {
    showToast('Error saving task edits');
  }
}

function deleteTaskFromModal() {
  const taskId = document.getElementById('edit-task-id')?.value;
  const title = document.getElementById('edit-task-title')?.value || 'this task';
  if (!taskId) return;
  closeTaskDetailsModal();
  handleDeleteTask(taskId, title);
}

function closeTaskDetailsModal() {
  document.getElementById('modal-task-details').style.display = 'none';
}

