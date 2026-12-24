/**
 * Activity page for PracticeRelay
 */

import { store } from './state.js';
import { api } from './api.js';
import {
  formatDate,
  getInitials,
  getAvatarColor,
  escapeHtml,
  navigate
} from './utils.js';
import { showToast } from './notifications.js';

/**
 * Render the activity page
 */
export async function renderActivity(container) {
  container.innerHTML = `
    <div class="activity-layout">
      <div class="activity-filters">
        <select class="activity-filter-select" id="activity-type-filter">
          <option value="">All Types</option>
          <option value="email">Email</option>
          <option value="call">Call</option>
          <option value="meeting">Meeting</option>
          <option value="note">Note</option>
        </select>
      </div>

      <div id="activity-timeline">
        <div class="loading"><div class="spinner"></div></div>
      </div>
    </div>
  `;

  await loadActivity();
  setupActivityListeners();
}

/**
 * Load activity data
 */
async function loadActivity() {
  const container = document.getElementById('activity-timeline');
  if (!container) return;

  try {
    // Get today data to access all accounts
    let todayData = store.getState().today;

    if (!todayData) {
      todayData = await api.getToday();
      store.setState({ today: todayData });
    }

    // Collect all accounts
    const allAccounts = [
      ...(todayData?.needs_action || []),
      ...(todayData?.on_hold || []),
      ...(todayData?.all_good || []),
      ...(todayData?.handled || [])
    ];

    // Load detailed data for accounts with recent activity
    const recentAccounts = allAccounts
      .filter(a => a.days_since !== null && a.days_since <= 30)
      .sort((a, b) => (a.days_since || 999) - (b.days_since || 999))
      .slice(0, 20);

    if (recentAccounts.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <svg class="empty-state-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>
          </svg>
          <h3 class="empty-state-title">No recent activity</h3>
          <p class="empty-state-description">Start logging interactions to see them here.</p>
        </div>
      `;
      return;
    }

    // Load interactions for each account
    const activityItems = [];
    for (const account of recentAccounts.slice(0, 10)) {
      try {
        const detail = await api.getAccount(account.id);
        const interactions = detail.interactions || [];

        for (const interaction of interactions.slice(0, 5)) {
          activityItems.push({
            ...interaction,
            accountId: account.id,
            accountName: account.name,
            accountStatus: account.status
          });
        }
      } catch (e) {
        console.warn(`Failed to load account ${account.id}:`, e);
      }
    }

    // Sort by date
    activityItems.sort((a, b) => {
      const dateA = new Date(a.occurred_at || 0);
      const dateB = new Date(b.occurred_at || 0);
      return dateB - dateA;
    });

    renderActivityTimeline(activityItems);

  } catch (error) {
    console.error('Failed to load activity:', error);
    container.innerHTML = `
      <div class="empty-state">
        <p class="text-muted">Failed to load activity. Please try again.</p>
        <button class="btn btn-primary" onclick="location.reload()">Retry</button>
      </div>
    `;
  }
}

/**
 * Render activity timeline
 */
function renderActivityTimeline(items) {
  const container = document.getElementById('activity-timeline');
  if (!container) return;

  if (items.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <svg class="empty-state-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>
        </svg>
        <h3 class="empty-state-title">No activity found</h3>
        <p class="empty-state-description">Try adjusting your filters.</p>
      </div>
    `;
    return;
  }

  // Group by date
  const grouped = groupByDate(items);

  container.innerHTML = Object.entries(grouped).map(([date, dayItems]) => `
    <div class="activity-day">
      <div class="activity-day-header">
        <span class="activity-day-date">${date}</span>
        <span class="activity-day-count">${dayItems.length} interaction${dayItems.length !== 1 ? 's' : ''}</span>
      </div>
      <div class="activity-day-items">
        ${dayItems.map(item => renderActivityItem(item)).join('')}
      </div>
    </div>
  `).join('');

  // Add click handlers for activity items
  container.querySelectorAll('[data-nav]').forEach(item => {
    item.style.cursor = 'pointer';
    item.addEventListener('click', () => navigate(item.dataset.nav));
  });
}

/**
 * Group items by date
 */
function groupByDate(items) {
  const groups = {};
  const now = store.getToday();
  const today = now.toDateString();
  const yesterday = new Date(now.getTime() - 86400000).toDateString();

  for (const item of items) {
    const date = new Date(item.occurred_at || Date.now());
    const dateStr = date.toDateString();

    let label;
    if (dateStr === today) {
      label = 'Today';
    } else if (dateStr === yesterday) {
      label = 'Yesterday';
    } else {
      label = formatDate(date, { includeYear: true });
    }

    if (!groups[label]) {
      groups[label] = [];
    }
    groups[label].push(item);
  }

  return groups;
}

/**
 * Render a single activity item
 */
function renderActivityItem(item) {
  const channelIcons = {
    email: `<path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/>`,
    call: `<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"/>`,
    meeting: `<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>`,
    note: `<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>`
  };

  const time = new Date(item.occurred_at || Date.now()).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit'
  });

  const itemType = item.type || 'note';

  return `
    <div class="activity-item" data-account="${item.accountId}" data-type="${itemType}" data-nav="/accounts/${item.accountId}">
      <span class="activity-item-time">${time}</span>

      <div class="activity-item-icon ${itemType}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          ${channelIcons[itemType] || channelIcons.note}
        </svg>
      </div>

      <div class="activity-item-content">
        <div class="activity-item-header">
          <span class="activity-item-account">${escapeHtml(item.accountName)}</span>
          <span class="activity-item-type">${itemType}</span>
        </div>
        ${item.notes ? `<div class="activity-item-notes">${escapeHtml(item.notes)}</div>` : ''}
      </div>
    </div>
  `;
}

/**
 * Setup activity listeners
 */
function setupActivityListeners() {
  const typeFilter = document.getElementById('activity-type-filter');

  const filterItems = () => {
    const type = typeFilter?.value || '';

    document.querySelectorAll('.activity-item').forEach(item => {
      const itemType = item.dataset.type || '';
      const matchesType = !type || itemType === type;
      item.style.display = matchesType ? '' : 'none';
    });

    // Update day visibility
    document.querySelectorAll('.activity-day').forEach(day => {
      const allItems = day.querySelectorAll('.activity-item');
      let visibleCount = 0;
      allItems.forEach(item => {
        if (item.style.display !== 'none') visibleCount++;
      });
      day.style.display = visibleCount > 0 ? '' : 'none';
    });
  };

  typeFilter?.addEventListener('change', filterItems);
}

export default renderActivity;
