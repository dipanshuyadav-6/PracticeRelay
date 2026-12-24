/**
 * Accounts page for PracticeRelay - Split Layout
 */

import { store } from './state.js';
import { api } from './api.js';
import {
  formatDate,
  getInitials,
  getAvatarColor,
  escapeHtml,
  truncate,
  navigate,
  createIcon
} from './utils.js';
import { showToast } from './notifications.js';
import { openInteractionModal } from './modals.js';

let selectedAccountId = null;

/**
 * Render the accounts page (split layout)
 */
export async function renderAccounts(container, params = {}) {
  const { status = '', q = '', sort = 'silence' } = params;

  container.innerHTML = `
    <div class="accounts-layout">
      <!-- Account Directory (Left) -->
      <div class="accounts-directory">
        <div class="accounts-filters">
          <button class="filter-btn ${status === '' ? 'active' : ''}" data-status="">All</button>
          <button class="filter-btn ${status === 'prospect' ? 'active' : ''}" data-status="prospect">Prospects</button>
          <button class="filter-btn ${status === 'customer' ? 'active' : ''}" data-status="customer">Customers</button>
        </div>

        <div class="accounts-list" id="accounts-list">
          <div class="loading"><div class="spinner"></div></div>
        </div>
      </div>

      <!-- Account Detail Panel (Right) -->
      <div class="account-detail-panel" id="account-detail-panel">
        <div class="account-detail-empty">
          <span>Select an account to view details</span>
        </div>
      </div>
    </div>
  `;

  // Setup event listeners
  setupAccountsListeners(params);

  // Load data
  await loadAccounts({ status, q, sort });
}

/**
 * Setup event listeners
 */
function setupAccountsListeners(initialParams) {
  const filterBtns = document.querySelectorAll('.filter-btn');

  // Filter buttons
  filterBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      const status = btn.dataset.status;
      filterBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      // Preserve search query from global search
      const globalSearch = document.getElementById('global-search');
      const q = globalSearch?.value || '';

      const params = new URLSearchParams();
      if (status) params.set('status', status);
      if (q) params.set('q', q);

      const queryString = params.toString();
      navigate(`/accounts${queryString ? '?' + queryString : ''}`);
    });
  });
}

/**
 * Load accounts from API
 */
async function loadAccounts(filters) {
  const container = document.getElementById('accounts-list');

  try {
    store.setState({ isLoading: true });
    const accounts = await api.getAccounts(filters);
    store.setState({ accounts });

    renderAccountsList(accounts);

  } catch (error) {
    console.error('Failed to load accounts:', error);
    showToast('error', 'Failed to load accounts');
    if (container) {
      container.innerHTML = `
        <div class="empty-state" style="padding: var(--space-6);">
          <p class="text-muted">Failed to load accounts.</p>
        </div>
      `;
    }
  } finally {
    store.setState({ isLoading: false });
  }
}

/**
 * Render accounts list in directory
 */
function renderAccountsList(accounts) {
  const container = document.getElementById('accounts-list');
  if (!container) return;

  if (accounts.length === 0) {
    container.innerHTML = `
      <div class="empty-state" style="padding: var(--space-6);">
        <h3 class="empty-state-title">No accounts found</h3>
        <p class="empty-state-description">Try adjusting your search or filters.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = accounts.map(account => renderAccountItem(account)).join('');

  // Add click handlers
  container.querySelectorAll('.account-item').forEach(item => {
    item.addEventListener('click', () => {
      selectAccount(item.dataset.id);
    });
  });

  // Auto-select first account if none selected
  if (!selectedAccountId && accounts.length > 0) {
    selectAccount(accounts[0].id);
  }
}

/**
 * Render a single account item in directory
 */
function renderAccountItem(account) {
  const initials = getInitials(account.name);
  const avatarColor = getAvatarColor(account.name);
  const isSelected = selectedAccountId === account.id;

  return `
    <div class="account-item ${isSelected ? 'selected' : ''}" data-id="${account.id}">
      <div class="account-item-avatar avatar ${avatarColor}">${initials}</div>
      <div class="account-item-info">
        <div class="account-item-name">${escapeHtml(account.name)}</div>
        <span class="account-item-status badge badge-${account.status}">${account.status}</span>
      </div>
    </div>
  `;
}

/**
 * Select an account and load details
 */
async function selectAccount(accountId) {
  selectedAccountId = accountId;

  // Update selection UI
  document.querySelectorAll('.account-item').forEach(item => {
    item.classList.toggle('selected', item.dataset.id === accountId);
  });

  // Load and show detail
  const detailPanel = document.getElementById('account-detail-panel');
  if (!detailPanel) return;

  detailPanel.innerHTML = '<div class="loading"><div class="spinner"></div></div>';

  try {
    const account = await api.getAccount(accountId);
    store.setState({ currentAccount: account });
    renderAccountDetail(detailPanel, account);
  } catch (error) {
    console.error('Failed to load account:', error);
    detailPanel.innerHTML = `
      <div class="account-detail-empty">
        <span>Failed to load account details</span>
      </div>
    `;
  }
}

/**
 * Render account detail panel
 */
function renderAccountDetail(container, account) {
  const initials = getInitials(account.name);
  const avatarColor = getAvatarColor(account.name);
  const contacts = account.contact_list || [];
  const interactions = account.interactions || [];

  container.innerHTML = `
    <!-- Header -->
    <div class="account-detail-header">
      <div class="account-detail-top">
        <div class="account-detail-avatar avatar avatar-lg ${avatarColor}">${initials}</div>
        <div class="account-detail-info">
          <h2 class="account-detail-name">${escapeHtml(account.name)}</h2>
          <div class="account-detail-meta">
            <span class="badge badge-${account.status}">${account.status}</span>
            ${account.days_since !== null ? `
              <span>Last contact: ${account.days_since === 0 ? 'Today' : account.days_since + ' days ago'}</span>
            ` : '<span>No contact yet</span>'}
          </div>
        </div>
      </div>

      ${contacts.length > 0 ? `
        <div class="account-contacts">
          ${contacts.slice(0, 3).map(c => `
            <div class="account-contact">
              <span class="account-contact-name">${escapeHtml(c.name)}</span>
              ${c.role ? `<span class="account-contact-role">${escapeHtml(c.role)}</span>` : ''}
            </div>
          `).join('')}
          ${contacts.length > 3 ? `<div class="account-contact"><span class="text-muted">+${contacts.length - 3} more</span></div>` : ''}
        </div>
      ` : ''}
    </div>

    <!-- AI Brief -->
    ${account.ai_brief ? `
      <div class="ai-brief-panel">
        <div class="ai-brief-header">
          <svg class="ai-brief-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"/>
            <path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/>
            <line x1="12" y1="17" x2="12.01" y2="17"/>
          </svg>
          <span class="ai-brief-label">AI Brief</span>
        </div>
        <div class="ai-brief-content">${escapeHtml(account.ai_brief.summary || '')}</div>
        ${account.ai_brief.next_action ? `
          <div class="ai-brief-action">
            <div class="ai-brief-action-label">Suggested Next Step</div>
            <div class="ai-brief-action-text">${escapeHtml(account.ai_brief.next_action)}</div>
          </div>
        ` : ''}
      </div>
    ` : ''}

    <!-- Timeline -->
    <div class="account-timeline">
      <div class="timeline-header">
        <h3 class="timeline-title">Recent Activity</h3>
        <button class="btn btn-primary btn-sm" id="add-interaction-detail">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
          </svg>
          Log Interaction
        </button>
      </div>

      ${interactions.length > 0 ? `
        <div class="timeline">
          ${interactions.slice(0, 10).map(interaction => renderTimelineItem(interaction)).join('')}
        </div>
      ` : `
        <div class="empty-state" style="padding: var(--space-6);">
          <p class="text-muted text-sm">No interactions yet</p>
        </div>
      `}
    </div>
  `;

  // Add interaction button handler
  const addBtn = document.getElementById('add-interaction-detail');
  addBtn?.addEventListener('click', () => {
    openInteractionModal(account.id);
  });
}

/**
 * Render a timeline item
 */
function renderTimelineItem(interaction) {
  const type = interaction.type || 'note';
  const icon = createIcon(type, 10);

  return `
    <div class="timeline-item">
      <div class="timeline-icon ${type}">
        ${icon.outerHTML}
      </div>
      <div class="timeline-content">
        <div class="timeline-meta">
          <span class="timeline-type">${type}</span>
          <span>${interaction.contact || ''}</span>
          <span>${formatDate(interaction.occurred_at)}</span>
        </div>
        <div class="timeline-notes">${escapeHtml(interaction.notes || '')}</div>
      </div>
    </div>
  `;
}

export default renderAccounts;
