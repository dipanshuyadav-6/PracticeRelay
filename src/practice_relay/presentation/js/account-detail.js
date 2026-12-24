/**
 * Account detail page for PracticeRelay
 */

import { store } from './state.js';
import { api } from './api.js';
import {
  formatDate,
  getInitials,
  getAvatarColor,
  escapeHtml,
  truncate,
  navigate
} from './utils.js';
import { showToast } from './notifications.js';
import { openInteractionModal } from './modals.js';

/**
 * Render the account detail page
 */
export async function renderAccountDetail(container, accountId) {
  container.innerHTML = `
    <div class="accounts-layout" style="height: calc(100vh - 180px);">
      <!-- Left: Back link and minimal nav -->
      <div class="accounts-directory" style="display: flex; flex-direction: column;">
        <div style="padding: var(--space-4);">
          <a href="/accounts" class="btn btn-ghost btn-sm">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="15 18 9 12 15 6"/>
            </svg>
            Back to Accounts
          </a>
        </div>
        <div id="quick-actions" style="padding: var(--space-4); flex: 1;">
          <h3 class="text-sm font-semibold text-secondary" style="margin-bottom: var(--space-3);">Quick Actions</h3>
          <div style="display: flex; flex-direction: column; gap: var(--space-2);">
            <button class="btn btn-secondary btn-sm" id="mark-done-btn" style="justify-content: flex-start;">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="20 6 9 17 4 12"/>
              </svg>
              Mark as Done
            </button>
            <button class="btn btn-secondary btn-sm" id="snooze-btn" style="justify-content: flex-start;">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>
              </svg>
              Snooze 1 Week
            </button>
            <button class="btn btn-ghost btn-sm" id="get-draft-btn" style="justify-content: flex-start;">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="m12 3-1.9 5.8a2 2 0 0 1-1.287 1.288L3 12l5.8 1.9a2 2 0 0 1 1.288 1.287L12 21l1.9-5.8a2 2 0 0 1 1.287-1.288L21 12l-5.8-1.9a2 2 0 0 1-1.288-1.287Z"/>
              </svg>
              Draft Follow-up
            </button>
          </div>
        </div>
        <div id="contacts-section" style="padding: var(--space-4); border-top: 1px solid var(--border-light);">
          <h3 class="text-sm font-semibold text-secondary" style="margin-bottom: var(--space-3);">Contacts</h3>
          <div id="contacts-content">
            <div class="loading"><div class="spinner spinner-sm"></div></div>
          </div>
        </div>
      </div>

      <!-- Right: Account Detail Panel -->
      <div class="account-detail-panel" id="account-detail-panel">
        <div class="loading"><div class="spinner"></div></div>
      </div>
    </div>
  `;

  // Store current account ID
  store.setState({ currentAccountId: accountId });

  // Load data
  await loadAccountDetail(accountId);

  // Setup event listeners
  setupDetailListeners(accountId);
}

/**
 * Load account detail from API
 */
async function loadAccountDetail(accountId) {
  const detailPanel = document.getElementById('account-detail-panel');

  try {
    store.setState({ isLoading: true });

    // Load account data and brief in parallel
    const [account, brief] = await Promise.all([
      api.getAccount(accountId),
      api.getAccountBrief(accountId)
    ]);

    store.setState({ currentAccount: account, currentBrief: brief });

    // Update page header
    const titleEl = document.getElementById('page-title');
    const subtitleEl = document.getElementById('page-subtitle');
    if (titleEl) titleEl.textContent = account.name;
    if (subtitleEl) subtitleEl.textContent = 'Account details';

    // Render sections
    renderContacts(account.contact_list || []);
    renderDetailPanel(account, brief, null);

    // Load AI insight asynchronously (non-blocking)
    loadAIInsight(accountId, account, brief);

  } catch (error) {
    console.error('Failed to load account:', error);
    showToast('error', 'Failed to load account details');

    if (detailPanel) {
      detailPanel.innerHTML = `
        <div class="account-detail-empty">
          <span>Failed to load account. Please try again.</span>
        </div>
      `;
    }
  } finally {
    store.setState({ isLoading: false });
  }
}

/**
 * Load AI insight asynchronously
 */
async function loadAIInsight(accountId, account, brief) {
  try {
    const insight = await api.getAccountInsight(accountId);
    store.setState({ currentInsight: insight });

    // Re-render the detail panel with AI insight
    renderDetailPanel(account, brief, insight);
  } catch (error) {
    console.error('Failed to load AI insight:', error);
    // Silently fail - the page still works without AI
  }
}

/**
 * Render the detail panel content
 */
function renderDetailPanel(account, brief, insight) {
  const container = document.getElementById('account-detail-panel');
  if (!container) return;

  const initials = getInitials(account.name);
  const avatarColor = getAvatarColor(account.name);
  const contacts = account.contact_list || [];
  const interactions = account.interactions || [];

  // Build AI Brief HTML
  const hasInsight = insight && insight.narrative && insight.narrative.length > 0;
  const isAIMode = insight?.mode === 'ai';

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
    </div>

    <!-- AI Brief -->
    <div class="ai-brief-panel">
      <div class="ai-brief-header">
        <svg class="ai-brief-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="m12 3-1.9 5.8a2 2 0 0 1-1.287 1.288L3 12l5.8 1.9a2 2 0 0 1 1.288 1.287L12 21l1.9-5.8a2 2 0 0 1 1.287-1.288L21 12l-5.8-1.9a2 2 0 0 1-1.288-1.287Z"/>
        </svg>
        <span class="ai-brief-label">${isAIMode ? 'AI Brief' : 'Brief'}</span>
        ${isAIMode ? '<span class="ai-badge">AI</span>' : ''}
      </div>

      ${hasInsight ? `
        <div class="ai-brief-content">
          ${insight.narrative.map(item => `<p>${escapeHtml(item.text)}</p>`).join('')}
        </div>

        ${insight.key_facts && insight.key_facts.length > 0 ? `
          <div class="ai-brief-facts">
            <div class="ai-brief-facts-label">Key Facts</div>
            <ul class="ai-brief-facts-list">
              ${insight.key_facts.map(fact => `
                <li><span class="fact-label">${escapeHtml(fact.label)}:</span> ${escapeHtml(fact.text)}</li>
              `).join('')}
            </ul>
          </div>
        ` : ''}

        ${insight.rationale?.text ? `
          <div class="ai-brief-action">
            <div class="ai-brief-action-label">Why This Next Step</div>
            <div class="ai-brief-action-text">${escapeHtml(insight.rationale.text)}</div>
          </div>
        ` : ''}
      ` : `
        <div class="ai-brief-loading">
          <div class="spinner spinner-sm"></div>
          <span>Loading AI insights...</span>
        </div>
      `}

      ${brief?.next_action?.text ? `
        <div class="ai-brief-action">
          <div class="ai-brief-action-label">Suggested Next Step</div>
          <div class="ai-brief-action-text">${escapeHtml(brief.next_action.text)}</div>
        </div>
      ` : ''}
    </div>

    <!-- Timeline -->
    <div class="account-timeline">
      <div class="timeline-header">
        <h3 class="timeline-title">Recent Activity</h3>
        <button class="btn-primary btn-sm" id="add-interaction-inline">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
          </svg>
          Log Interaction
        </button>
      </div>

      ${interactions.length > 0 ? `
        <div class="timeline">
          ${interactions.slice(0, 10).map(item => renderTimelineItem(item, account.contact_list)).join('')}
        </div>
      ` : `
        <div class="empty-state" style="padding: var(--space-6);">
          <p class="text-muted text-sm">No interactions yet</p>
        </div>
      `}
    </div>
  `;

  // Add interaction button handler
  document.getElementById('add-interaction-inline')?.addEventListener('click', () => {
    openInteractionModal(account.id);
  });
}

/**
 * Render a timeline item
 */
function renderTimelineItem(item, contactList = []) {
  const typeIcons = {
    email: `<path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/>`,
    call: `<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.127.96.361 1.903.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.907.339 1.85.573 2.81.7A2 2 0 0 1 22 16.92z"/>`,
    meeting: `<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>`,
    note: `<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>`
  };

  const type = item.type || 'note';
  const contactMap = {};
  if (contactList) {
    contactList.forEach(c => { contactMap[c.id] = c.name; });
  }
  const contactName = contactMap[item.contact_id] || item.contact || '';

  return `
    <div class="timeline-item">
      <div class="timeline-icon ${type}">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          ${typeIcons[type] || typeIcons.note}
        </svg>
      </div>
      <div class="timeline-content">
        <div class="timeline-meta">
          <span class="timeline-type">${type}</span>
          ${contactName ? `<span>${escapeHtml(contactName)}</span>` : ''}
          <span>${formatDate(item.occurred_at)}</span>
        </div>
        ${item.notes ? `<div class="timeline-notes">${escapeHtml(item.notes)}</div>` : ''}
      </div>
    </div>
  `;
}

/**
 * Setup event listeners for account detail
 */
function setupDetailListeners(accountId) {
  // Mark as done
  document.getElementById('mark-done-btn')?.addEventListener('click', async () => {
    try {
      await api.recordAction(accountId, 'done');
      showToast('success', 'Marked as done');
      navigate('/');
    } catch (error) {
      showToast('error', 'Failed to mark as done');
    }
  });

  // Snooze
  document.getElementById('snooze-btn')?.addEventListener('click', async () => {
    try {
      await api.recordAction(accountId, 'snooze', 7);
      showToast('success', 'Snoozed for 1 week');
      navigate('/');
    } catch (error) {
      showToast('error', 'Failed to snooze');
    }
  });

  // Draft follow-up
  document.getElementById('get-draft-btn')?.addEventListener('click', async () => {
    const btn = document.getElementById('get-draft-btn');
    btn.disabled = true;
    const originalHtml = btn.innerHTML;
    btn.innerHTML = '<div class="spinner spinner-sm"></div>';

    try {
      const draft = await api.getAccountDraft(accountId);
      showDraftModal(draft);
    } catch (error) {
      showToast('error', 'Failed to generate draft');
    } finally {
      btn.disabled = false;
      btn.innerHTML = originalHtml;
    }
  });
}

/**
 * Render contacts list
 */
function renderContacts(contacts) {
  const container = document.getElementById('contacts-content');
  if (!container) return;

  if (contacts.length === 0) {
    container.innerHTML = `<p class="text-muted text-sm">No contacts added yet.</p>`;
    return;
  }

  container.innerHTML = `
    <div class="contacts-list">
      ${contacts.map(contact => `
        <div class="contact-item">
          <div class="avatar avatar-sm ${getAvatarColor(contact.name)}">${getInitials(contact.name)}</div>
          <div class="contact-info">
            <span class="contact-name">${escapeHtml(contact.name)}</span>
            ${contact.role ? `<span class="contact-role">${escapeHtml(contact.role)}</span>` : ''}
          </div>
          ${contact.email ? `
            <a href="mailto:${contact.email}" class="contact-action" title="Send email">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/>
                <polyline points="22,6 12,13 2,6"/>
              </svg>
            </a>
          ` : ''}
        </div>
      `).join('')}
    </div>
  `;
}

/**
 * Show draft modal
 */
function showDraftModal(draft) {
  const backdrop = document.getElementById('modal-backdrop');
  const modal = document.getElementById('modal');
  const title = document.getElementById('modal-title');
  const body = document.getElementById('modal-body');
  const footer = document.getElementById('modal-footer');

  if (!backdrop || !modal) return;

  title.textContent = 'AI-Generated Follow-up Draft';

  body.innerHTML = `
    <div class="draft-modal">
      ${draft.subject ? `
        <div class="draft-field">
          <label class="draft-label">Subject</label>
          <input type="text" class="form-input" value="${escapeHtml(draft.subject)}" readonly>
        </div>
      ` : ''}
      <div class="draft-field">
        <label class="draft-label">Message</label>
        <textarea class="form-textarea" rows="8" readonly>${escapeHtml(draft.body || draft.text || draft.draft)}</textarea>
      </div>
    </div>
  `;

  footer.innerHTML = `
    <button class="btn btn-secondary" id="modal-close-btn">Close</button>
    <button class="btn btn-primary" id="copy-draft-btn">
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>
        <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
      </svg>
      Copy to Clipboard
    </button>
  `;

  backdrop.classList.add('show');

  // Event handlers
  const closeModal = () => backdrop.classList.remove('show');

  document.getElementById('modal-close')?.addEventListener('click', closeModal);
  document.getElementById('modal-close-btn')?.addEventListener('click', closeModal);
  backdrop.addEventListener('click', (e) => {
    if (e.target === backdrop) closeModal();
  });

  document.getElementById('copy-draft-btn')?.addEventListener('click', async () => {
    const text = draft.body || draft.text || draft.draft;
    try {
      await navigator.clipboard.writeText(text);
      showToast('success', 'Draft copied to clipboard');
    } catch {
      showToast('error', 'Failed to copy');
    }
  });
}

export default renderAccountDetail;
