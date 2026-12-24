/**
 * Dashboard rendering for PracticeRelay - Ocean Navy Design
 */

import { store } from './state.js';
import { api } from './api.js';
import {
  formatDate,
  getInitials,
  getAvatarColor,
  truncate,
  escapeHtml,
  navigate,
  createIcon
} from './utils.js';
import { renderDonutChart, renderAreaChart } from './charts.js';
import { showToast } from './notifications.js';

/**
 * Render the dashboard page
 */
export async function renderDashboard(container) {
  container.innerHTML = `
    <!-- Needs Your Attention Section -->
    <section class="attention-section">
      <div class="attention-header">
        <div>
          <h2 class="attention-title">Needs Your Attention</h2>
          <p class="attention-subtitle" id="attention-subtitle">Loading...</p>
        </div>
      </div>
      <div class="attention-list" id="attention-list">
        <div class="loading"><div class="spinner"></div></div>
      </div>
    </section>

    <!-- Workspace Snapshot -->
    <section class="snapshot-section">
      <h2 class="snapshot-title">Workspace Snapshot</h2>
      <div class="snapshot-grid" id="snapshot-grid">
        ${renderKPISkeleton()}
      </div>
    </section>

    <!-- Analytics Row -->
    <div class="analytics-row">
      <!-- Activity Chart -->
      <div class="activity-chart-panel">
        <div class="chart-header">
          <div>
            <h3 class="chart-title">Interactions</h3>
            <p class="chart-subtitle">Your outreach activity</p>
          </div>
          <div class="chart-controls">
            <button class="chart-range-btn active" data-range="7">7 days</button>
            <button class="chart-range-btn" data-range="30">30 days</button>
            <button class="chart-range-btn" data-range="all">All</button>
          </div>
        </div>
        <div class="chart-container" id="activity-chart-container">
          <div class="loading"><div class="spinner"></div></div>
        </div>
      </div>

      <!-- Relationship Mix -->
      <div class="relationship-panel">
        <h3 class="relationship-title">Relationship Mix</h3>
        <p class="relationship-subtitle">Account breakdown</p>
        <div class="relationship-chart-wrap" id="relationship-chart-wrap">
          <div class="loading"><div class="spinner spinner-sm"></div></div>
        </div>
      </div>
    </div>

    <!-- Recent Activity Feed -->
    <section class="activity-feed-section">
      <div class="activity-feed-header">
        <h2 class="activity-feed-title">Recent Activity</h2>
        <a href="/activity" class="btn btn-ghost btn-sm">View All</a>
      </div>
      <div class="activity-feed-panel" id="activity-feed">
        <div class="loading"><div class="spinner"></div></div>
      </div>
    </section>
  `;

  // Load data
  await loadDashboardData();
}

/**
 * Load dashboard data from API
 */
async function loadDashboardData() {
  try {
    store.setState({ isLoading: true });

    const todayData = await api.getToday();
    store.setState({ today: todayData });

    // Update UI
    renderKPICards();
    renderAttentionList();
    renderRelationshipChart();
    renderActivityChart();
    renderActivityFeed();

  } catch (error) {
    console.error('Failed to load dashboard:', error);
    showToast('error', 'Failed to load dashboard data');
  } finally {
    store.setState({ isLoading: false });
  }
}

/**
 * Render KPI skeleton
 */
function renderKPISkeleton() {
  return `
    <div class="kpi-card">
      <div class="kpi-card-content">
        <div class="skeleton" style="width:80px;height:16px;margin-bottom:8px;"></div>
        <div class="skeleton" style="width:48px;height:36px;"></div>
      </div>
    </div>
  `.repeat(4);
}

/**
 * Render KPI cards
 */
function renderKPICards() {
  const counts = store.getCounts();
  const container = document.getElementById('snapshot-grid');
  if (!container) return;

  container.innerHTML = `
    <div class="kpi-card highlight" data-nav="/accounts">
      <div class="kpi-card-content">
        <div class="kpi-card-label">Total Accounts</div>
        <div class="kpi-card-value">${counts.total}</div>
        <div class="kpi-card-subtext">All relationships</div>
      </div>
      <svg class="kpi-card-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
        <circle cx="9" cy="7" r="4"/>
        <path d="M23 21v-2a4 4 0 0 0-3-3.87"/>
        <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
      </svg>
    </div>

    <div class="kpi-card" data-nav="/accounts?status=prospect">
      <div class="kpi-card-content">
        <div class="kpi-card-label">Prospects</div>
        <div class="kpi-card-value">${counts.prospects}</div>
        <div class="kpi-card-subtext">In pipeline</div>
      </div>
      <svg class="kpi-card-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <circle cx="12" cy="12" r="10"/>
        <line x1="12" y1="8" x2="12" y2="16"/>
        <line x1="8" y1="12" x2="16" y2="12"/>
      </svg>
    </div>

    <div class="kpi-card" data-nav="/accounts?status=customer">
      <div class="kpi-card-content">
        <div class="kpi-card-label">Customers</div>
        <div class="kpi-card-value">${counts.customers}</div>
        <div class="kpi-card-subtext">Active clients</div>
      </div>
      <svg class="kpi-card-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
        <polyline points="22 4 12 14.01 9 11.01"/>
      </svg>
    </div>

    <div class="kpi-card" data-nav="/followups">
      <div class="kpi-card-content">
        <div class="kpi-card-label">Needs Attention</div>
        <div class="kpi-card-value">${counts.needsAttention}</div>
        <div class="kpi-card-subtext">Follow up today</div>
      </div>
      <svg class="kpi-card-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <circle cx="12" cy="12" r="10"/>
        <line x1="12" y1="8" x2="12" y2="12"/>
        <line x1="12" y1="16" x2="12.01" y2="16"/>
      </svg>
    </div>
  `;

  // Add click handlers for KPI cards
  container.querySelectorAll('[data-nav]').forEach(card => {
    card.style.cursor = 'pointer';
    card.addEventListener('click', () => navigate(card.dataset.nav));
  });
}

/**
 * Render attention list as compact rows
 */
function renderAttentionList() {
  const { today } = store.getState();
  const container = document.getElementById('attention-list');
  const subtitleEl = document.getElementById('attention-subtitle');

  if (!container || !today) return;

  const needsAction = today.needs_action || [];

  if (subtitleEl) {
    if (needsAction.length > 0) {
      subtitleEl.textContent = `${needsAction.length} account${needsAction.length !== 1 ? 's' : ''} need${needsAction.length === 1 ? 's' : ''} your attention`;
    } else {
      subtitleEl.textContent = 'All accounts are in good standing';
    }
  }

  if (needsAction.length === 0) {
    container.innerHTML = `
      <div class="empty-state" style="padding: var(--space-8);">
        <svg class="empty-state-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
          <polyline points="22 4 12 14.01 9 11.01"/>
        </svg>
        <h3 class="empty-state-title">All caught up!</h3>
        <p class="empty-state-description">No accounts need immediate attention right now.</p>
      </div>
    `;
    return;
  }

  // Show top 5 as compact rows
  container.innerHTML = needsAction.slice(0, 5).map(account => renderAttentionRow(account)).join('');

  // Add click handlers
  container.querySelectorAll('.attention-row').forEach(row => {
    row.addEventListener('click', () => {
      navigate(`/accounts/${row.dataset.account}`);
    });
  });
}

/**
 * Render a single attention row
 */
function renderAttentionRow(account) {
  const initials = getInitials(account.name);
  const avatarColor = getAvatarColor(account.name);
  const nextAction = account.next_action || {};
  const reasons = account.reasons || [];
  const primaryReason = reasons[0]?.text || 'Follow-up needed';

  return `
    <div class="attention-row" data-account="${account.id}">
      <div class="attention-row-avatar ${avatarColor}">${initials}</div>
      <div class="attention-row-info">
        <div class="attention-row-name">${escapeHtml(account.name)}</div>
        <div class="attention-row-reason">${escapeHtml(truncate(primaryReason, 50))}</div>
      </div>
      <div class="attention-row-action">${nextAction.text ? escapeHtml(truncate(nextAction.text, 25)) : 'Review'}</div>
      <div class="attention-row-date">${account.days_since !== null ? (account.days_since === 0 ? 'Today' : `${account.days_since}d`) : ''}</div>
      <svg class="attention-row-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <polyline points="9 18 15 12 9 6"/>
      </svg>
    </div>
  `;
}

/**
 * Render relationship donut chart
 */
function renderRelationshipChart() {
  const counts = store.getCounts();
  const container = document.getElementById('relationship-chart-wrap');
  if (!container) return;

  const total = counts.total || 1;
  const prospectsPercent = Math.round((counts.prospects / total) * 100);
  const customersPercent = Math.round((counts.customers / total) * 100);

  container.innerHTML = `
    <div class="relationship-donut">
      <svg viewBox="0 0 100 100" id="relationship-donut-svg"></svg>
      <div class="relationship-donut-center">
        <div class="relationship-donut-value">${counts.total}</div>
        <div class="relationship-donut-label">Total</div>
      </div>
    </div>
    <div class="relationship-legend">
      <div class="relationship-legend-item" data-nav="/accounts?status=prospect">
        <div class="relationship-legend-label">
          <span class="relationship-legend-dot prospects"></span>
          <span class="relationship-legend-text">Prospects</span>
        </div>
        <span class="relationship-legend-value">${counts.prospects}</span>
      </div>
      <div class="relationship-legend-item" data-nav="/accounts?status=customer">
        <div class="relationship-legend-label">
          <span class="relationship-legend-dot customers"></span>
          <span class="relationship-legend-text">Customers</span>
        </div>
        <span class="relationship-legend-value">${counts.customers}</span>
      </div>
    </div>
  `;

  // Render donut
  const data = [
    { label: 'Prospects', value: counts.prospects, color: 'var(--blue-300)' },
    { label: 'Customers', value: counts.customers, color: 'var(--blue-100)' }
  ];
  renderDonutChart('relationship-donut-svg', data);

  // Add click handlers for legend items
  container.querySelectorAll('[data-nav]').forEach(item => {
    item.style.cursor = 'pointer';
    item.addEventListener('click', () => navigate(item.dataset.nav));
  });

  // Add insight if relevant
  if (counts.needsAttention > 0) {
    const insightDiv = document.createElement('div');
    insightDiv.className = 'relationship-insight';
    insightDiv.textContent = `${counts.needsAttention} account${counts.needsAttention !== 1 ? 's' : ''} need attention today`;
    container.appendChild(insightDiv);
  }
}

/**
 * Render activity area chart
 */
function renderActivityChart() {
  const { today } = store.getState();
  const container = document.getElementById('activity-chart-container');
  if (!container) return;

  // Collect interactions from accounts
  const allAccounts = [
    ...(today?.needs_action || []),
    ...(today?.on_hold || []),
    ...(today?.all_good || []),
    ...(today?.handled || [])
  ];

  // Group by days ago
  const dayBuckets = {};
  for (let i = 0; i < 7; i++) {
    dayBuckets[i] = 0;
  }

  for (const account of allAccounts) {
    if (account.days_since !== null && account.days_since < 7) {
      dayBuckets[account.days_since]++;
    }
  }

  const labels = ['Today', '1d', '2d', '3d', '4d', '5d', '6d'];
  const data = labels.map((label, i) => ({
    label,
    value: dayBuckets[i] || 0
  }));

  // Render area chart
  container.innerHTML = renderAreaChart(data);

  // Add filter handlers
  document.querySelectorAll('.chart-range-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      document.querySelectorAll('.chart-range-btn').forEach(b => b.classList.remove('active'));
      e.currentTarget.classList.add('active');
    });
  });
}

/**
 * Render activity feed
 */
function renderActivityFeed() {
  const { today } = store.getState();
  const container = document.getElementById('activity-feed');
  if (!container) return;

  const allAccounts = [
    ...(today?.needs_action || []),
    ...(today?.on_hold || []),
    ...(today?.all_good || []),
    ...(today?.handled || [])
  ].slice(0, 6);

  if (allAccounts.length === 0) {
    container.innerHTML = `
      <div class="empty-state" style="padding: var(--space-6);">
        <p class="text-muted text-sm">No recent activity</p>
      </div>
    `;
    return;
  }

  // Create activity items from accounts
  const activities = allAccounts
    .filter(a => a.days_since !== null)
    .map(a => ({
      type: 'email',
      account: a.name,
      accountId: a.id,
      date: a.days_since === 0 ? 'Today' : `${a.days_since}d ago`,
      notes: a.next_action?.text || 'Last contacted'
    }));

  container.innerHTML = activities.map(activity => `
    <div class="activity-feed-item" data-nav="/accounts/${activity.accountId}">
      <div class="activity-feed-icon ${activity.type}">
        ${createIcon(activity.type, 16).outerHTML}
      </div>
      <div class="activity-feed-avatar avatar avatar-sm ${getAvatarColor(activity.account)}">
        ${getInitials(activity.account)}
      </div>
      <div class="activity-feed-content">
        <div class="activity-feed-header-row">
          <span class="activity-feed-account">${escapeHtml(activity.account)}</span>
        </div>
        <div class="activity-feed-notes">${escapeHtml(truncate(activity.notes, 50))}</div>
      </div>
      <span class="activity-feed-date">${activity.date}</span>
    </div>
  `).join('');

  // Add click handlers for activity feed items
  container.querySelectorAll('[data-nav]').forEach(item => {
    item.style.cursor = 'pointer';
    item.addEventListener('click', () => navigate(item.dataset.nav));
  });
}

export default renderDashboard;
