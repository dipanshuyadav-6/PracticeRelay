/**
 * Follow-ups page for PracticeRelay
 */

import { store } from './state.js';
import { formatDate, escapeHtml, getInitials, getAvatarColor } from './utils.js';
import { showToast } from './notifications.js';
import { openFollowupModal, openConfirmModal } from './modals.js';

/**
 * Render the follow-ups page
 */
export async function renderFollowups(container) {
  await store.loadFollowups();
  container.innerHTML = `
    <div class="followups-layout">
      <div class="section-header">
        <div>
          <p class="text-muted text-sm" id="followups-subtitle">Manage your to-do items</p>
        </div>
        <button class="btn-primary btn-sm" id="add-followup-btn">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
          </svg>
          Add Follow-up
        </button>
      </div>

      <div class="followups-container" id="followups-container">
        ${renderFollowupsContent()}
      </div>
    </div>
  `;

  setupFollowupsListeners();
  updateFollowupBadge();
}

/**
 * Render follow-ups content
 */
function renderFollowupsContent() {
  const groups = store.getGroupedFollowups();
  const hasAny = groups.overdue.length + groups.today.length + groups.upcoming.length + groups.completed.length > 0;

  if (!hasAny) {
    return `
      <div class="empty-state">
        <svg class="empty-state-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
          <polyline points="22 4 12 14.01 9 11.01"/>
        </svg>
        <h3 class="empty-state-title">No follow-ups yet</h3>
        <p class="empty-state-description">Create follow-ups to keep track of things you need to do.</p>
        <button class="btn btn-primary" id="empty-add-followup">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>
          </svg>
          Add Your First Follow-up
        </button>
      </div>
    `;
  }

  let html = '';

  // Overdue section
  if (groups.overdue.length > 0) {
    html += renderFollowupSection('Overdue', groups.overdue, 'overdue');
  }

  // Today section
  if (groups.today.length > 0) {
    html += renderFollowupSection('Today', groups.today, 'today');
  }

  // Upcoming section
  if (groups.upcoming.length > 0) {
    html += renderFollowupSection('Upcoming', groups.upcoming, 'upcoming');
  }

  // Completed section (collapsed by default)
  if (groups.completed.length > 0) {
    html += `
      <section class="followups-section followups-section-completed">
        <button class="followups-section-toggle" id="toggle-completed">
          <svg class="toggle-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="6 9 12 15 18 9"/>
          </svg>
          <span class="followups-section-title">Completed</span>
          <span class="followups-section-count">${groups.completed.length}</span>
        </button>
        <div class="followups-section-content" id="completed-content" style="display: none;">
          ${groups.completed.map(f => renderFollowupItem(f, true)).join('')}
        </div>
      </section>
    `;
  }

  return html;
}

/**
 * Render a follow-up section
 */
function renderFollowupSection(title, items, type) {
  return `
    <section class="followups-section followups-section-${type}">
      <div class="followups-section-header">
        <h2 class="followups-section-title">${title}</h2>
        <span class="followups-section-count">${items.length}</span>
      </div>
      <div class="followups-list">
        ${items.map(f => renderFollowupItem(f, false)).join('')}
      </div>
    </section>
  `;
}

/**
 * Render a single follow-up item
 */
function renderFollowupItem(followup, isCompleted) {
  const dueText = followup.dueDate ? formatDate(followup.dueDate) : 'No due date';

  return `
    <div class="followup-item ${isCompleted ? 'completed' : ''}" data-id="${followup.id}">
      <label class="followup-checkbox">
        <input type="checkbox" ${followup.completed ? 'checked' : ''} data-toggle="${followup.id}">
        <span class="followup-checkmark">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3">
            <polyline points="20 6 9 17 4 12"/>
          </svg>
        </span>
      </label>

      <div class="followup-content">
        <div class="followup-title">${escapeHtml(followup.title)}</div>
        ${followup.notes ? `
          <div class="followup-notes">${escapeHtml(followup.notes)}</div>
        ` : ''}
        <div class="followup-meta">
          <span class="followup-due ${followup.dueDate && !isCompleted ? 'has-due' : ''}">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="3" y="4" width="18" height="18" rx="2" ry="2"/>
              <line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/>
              <line x1="3" y1="10" x2="21" y2="10"/>
            </svg>
            ${dueText}
          </span>
          ${followup.source === 'ai' ? `
            <span class="followup-source">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="m12 3-1.9 5.8a2 2 0 0 1-1.287 1.288L3 12l5.8 1.9a2 2 0 0 1 1.288 1.287L12 21l1.9-5.8a2 2 0 0 1 1.287-1.288L21 12l-5.8-1.9a2 2 0 0 1-1.288-1.287Z"/>
              </svg>
              AI suggested
            </span>
          ` : ''}
        </div>
      </div>

      <button class="followup-delete" data-delete="${followup.id}" title="Delete follow-up">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <polyline points="3 6 5 6 21 6"/>
          <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
        </svg>
      </button>
    </div>
  `;
}

/**
 * Setup event listeners
 */
function setupFollowupsListeners() {
  // Add followup button
  document.getElementById('add-followup-btn')?.addEventListener('click', () => {
    openFollowupModal(null, refreshFollowups);
  });

  // Empty state add button
  document.getElementById('empty-add-followup')?.addEventListener('click', () => {
    openFollowupModal(null, refreshFollowups);
  });

  // Toggle completed section
  document.getElementById('toggle-completed')?.addEventListener('click', (e) => {
    const content = document.getElementById('completed-content');
    const icon = e.currentTarget.querySelector('.toggle-icon');
    if (content) {
      const isHidden = content.style.display === 'none';
      content.style.display = isHidden ? 'block' : 'none';
      icon.style.transform = isHidden ? 'rotate(180deg)' : '';
    }
  });

  // Delegate checkbox and delete events
  document.getElementById('followups-container')?.addEventListener('click', (e) => {
    const toggleInput = e.target.closest('[data-toggle]');
    const deleteBtn = e.target.closest('[data-delete]');

    if (toggleInput) {
      const isChecked = toggleInput.checked;
      store.setFollowupCompleted(toggleInput.dataset.toggle, isChecked)
        .then(() => {
          showToast('success', isChecked ? 'Marked as complete' : 'Marked as incomplete');
          refreshFollowups();
        })
        .catch(err => showToast('error', err.message));
    }

    if (deleteBtn) {
      e.stopPropagation();
      const id = deleteBtn.dataset.delete;
      openConfirmModal(
        'Delete Follow-up',
        'Are you sure you want to delete this follow-up?',
        'Delete',
        () => {
          store.deleteFollowup(id)
            .then(() => {
              showToast('success', 'Follow-up removed');
              refreshFollowups();
            })
            .catch(err => showToast('error', err.message));
        }
      );
    }
  });
}

/**
 * Refresh follow-ups display
 */
function refreshFollowups() {
  const container = document.getElementById('followups-container');
  if (container) {
    container.innerHTML = renderFollowupsContent();
    setupFollowupsListeners();
  }
  updateFollowupBadge();
}

/**
 * Update the follow-up badge in sidebar
 */
export function updateFollowupBadge() {
  const badge = document.getElementById('followup-badge');
  if (!badge) return;

  const count = store.getPendingFollowupCount();
  if (count > 0) {
    badge.textContent = count > 99 ? '99+' : count;
    badge.style.display = 'inline-flex';
  } else {
    badge.style.display = 'none';
  }
}

export default renderFollowups;
