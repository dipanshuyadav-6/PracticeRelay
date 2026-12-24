/**
 * Modal components for PracticeRelay
 */

import { api } from './api.js';
import { store } from './state.js';
import { showToast } from './notifications.js';
import { escapeHtml } from './utils.js';

/**
 * Open the add interaction modal
 */
export async function openInteractionModal(accountId, callback = null) {
  const backdrop = document.getElementById('modal-backdrop');
  const title = document.getElementById('modal-title');
  const body = document.getElementById('modal-body');
  const footer = document.getElementById('modal-footer');

  if (!backdrop) return;

  let contacts = [];
  try {
    contacts = (await api.getAccount(accountId)).contact_list || [];
  } catch (err) {
    showToast('error', err.message);
    return;
  }

  title.textContent = 'Log Interaction';

  body.innerHTML = `
    <form id="interaction-form" class="modal-form">
      <div class="form-group">
        <label class="form-label" for="interaction-channel">Channel</label>
        <select class="form-select" id="interaction-channel" name="channel" required>
          <option value="">Select channel...</option>
          <option value="email">Email</option>
          <option value="call">Call</option>
          <option value="meeting">Meeting</option>
          <option value="note">Note</option>
        </select>
      </div>

      <div class="form-group">
        <label class="form-label" for="interaction-direction">Direction</label>
        <div class="form-radio-group">
          <label class="form-radio">
            <input type="radio" name="direction" value="outbound" checked>
            <span>Outbound (we reached out)</span>
          </label>
          <label class="form-radio">
            <input type="radio" name="direction" value="inbound">
            <span>Inbound (they reached out)</span>
          </label>
        </div>
      </div>

      ${contacts.length > 0 ? `
        <div class="form-group">
          <label class="form-label" for="interaction-contact">Contact</label>
          <select class="form-select" id="interaction-contact" name="contact_id" required>
            ${contacts.map(c => `<option value="${c.id}">${escapeHtml(c.name)}</option>`).join('')}
          </select>
        </div>
      ` : ''}

      <div class="form-group">
        <label class="form-label" for="interaction-summary">Summary</label>
        <textarea
          class="form-textarea"
          id="interaction-summary"
          name="summary"
          rows="4"
          placeholder="Brief summary of the interaction..."
          required
        ></textarea>
      </div>

      <div class="form-group">
        <label class="form-label" for="interaction-date">Date</label>
        <input
          type="datetime-local"
          class="form-input"
          id="interaction-date"
          name="occurred_at"
          value="${store.getTodayISO()}T09:00"
        >
      </div>
    </form>
  `;

  footer.innerHTML = `
    <button class="btn btn-secondary" type="button" id="modal-cancel">Cancel</button>
    <button class="btn btn-primary" type="submit" form="interaction-form" id="modal-submit">
      Save Interaction
    </button>
  `;

  backdrop.classList.add('show');

  // Event handlers
  const closeModal = () => {
    backdrop.classList.remove('show');
  };

  document.getElementById('modal-close')?.addEventListener('click', closeModal);
  document.getElementById('modal-cancel')?.addEventListener('click', closeModal);
  backdrop.addEventListener('click', (e) => {
    if (e.target === backdrop) closeModal();
  });

  document.getElementById('interaction-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    const submitBtn = document.getElementById('modal-submit');

    submitBtn.disabled = true;
    submitBtn.textContent = 'Saving...';

    const data = {
      contact_id: form.contact_id?.value || '',
      type: form.channel.value,
      occurred_at: form.occurred_at.value ? form.occurred_at.value.split('T')[0] : store.getTodayISO(),
      notes: form.summary.value
    };

    try {
      await api.createInteraction(accountId, data);
      showToast('success', 'Interaction logged');
      closeModal();

      if (callback) {
        callback();
      } else {
        // Reload the page
        window.location.reload();
      }
    } catch (error) {
      console.error('Failed to create interaction:', error);
      showToast('error', error.message || 'Failed to log interaction');
      submitBtn.disabled = false;
      submitBtn.textContent = 'Save Interaction';
    }
  });
}

/**
 * Open the add signal modal
 */
export function openSignalModal(accountId, callback = null) {
  const backdrop = document.getElementById('modal-backdrop');
  const title = document.getElementById('modal-title');
  const body = document.getElementById('modal-body');
  const footer = document.getElementById('modal-footer');

  if (!backdrop) return;

  title.textContent = 'Add Signal';

  body.innerHTML = `
    <form id="signal-form" class="modal-form">
      <div class="form-group">
        <label class="form-label" for="signal-type">Signal Type</label>
        <select class="form-select" id="signal-type" name="type" required>
          <option value="">Select type...</option>
          <option value="open_item">Open Item (waiting for response)</option>
          <option value="deadline">Deadline (time-sensitive)</option>
          <option value="hold">Hold (paused for a reason)</option>
          <option value="tag">Tag (general note)</option>
        </select>
      </div>

      <div class="form-group">
        <label class="form-label" for="signal-side">Side</label>
        <div class="form-radio-group">
          <label class="form-radio">
            <input type="radio" name="side" value="us" checked>
            <span>Us (ball is in our court)</span>
          </label>
          <label class="form-radio">
            <input type="radio" name="side" value="them">
            <span>Them (ball is in their court)</span>
          </label>
        </div>
      </div>

      <div class="form-group">
        <label class="form-label" for="signal-text">Description</label>
        <input
          type="text"
          class="form-input"
          id="signal-text"
          name="text"
          placeholder="e.g., Waiting for proposal feedback"
          required
        >
      </div>

      <div class="form-group" id="due-date-group">
        <label class="form-label" for="signal-due">Due Date (optional)</label>
        <input
          type="date"
          class="form-input"
          id="signal-due"
          name="due_date"
        >
      </div>
    </form>
  `;

  footer.innerHTML = `
    <button class="btn btn-secondary" type="button" id="modal-cancel">Cancel</button>
    <button class="btn btn-primary" type="submit" form="signal-form" id="modal-submit">
      Add Signal
    </button>
  `;

  backdrop.classList.add('show');

  // Event handlers
  const closeModal = () => {
    backdrop.classList.remove('show');
  };

  document.getElementById('modal-close')?.addEventListener('click', closeModal);
  document.getElementById('modal-cancel')?.addEventListener('click', closeModal);
  backdrop.addEventListener('click', (e) => {
    if (e.target === backdrop) closeModal();
  });

  document.getElementById('signal-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    const submitBtn = document.getElementById('modal-submit');

    submitBtn.disabled = true;
    submitBtn.textContent = 'Adding...';

    const data = {
      kind: form.type.value,
      description: form.text.value,
      source_ids: [],
      side: form.side.value
    };

    if (form.due_date?.value) {
      data.due_date = form.due_date.value;
    }

    // For tag type, include the tag field
    if (form.type.value === 'tag') {
      data.tag = form.text.value.split(' ')[0];
    }

    try {
      await api.addSignal(accountId, data);
      showToast('success', 'Signal added');
      closeModal();

      if (callback) {
        callback();
      } else {
        window.location.reload();
      }
    } catch (error) {
      console.error('Failed to add signal:', error);
      showToast('error', 'Failed to add signal');
      submitBtn.disabled = false;
      submitBtn.textContent = 'Add Signal';
    }
  });
}

/**
 * Open confirmation modal
 */
export function openConfirmModal(title, message, confirmLabel = 'Confirm', callback = null) {
  const backdrop = document.getElementById('modal-backdrop');
  const modalTitle = document.getElementById('modal-title');
  const body = document.getElementById('modal-body');
  const footer = document.getElementById('modal-footer');

  if (!backdrop) return;

  modalTitle.textContent = title;
  body.innerHTML = `<p class="modal-message">${escapeHtml(message)}</p>`;

  footer.innerHTML = `
    <button class="btn btn-secondary" type="button" id="modal-cancel">Cancel</button>
    <button class="btn btn-primary" type="button" id="modal-confirm">${confirmLabel}</button>
  `;

  backdrop.classList.add('show');

  const closeModal = () => {
    backdrop.classList.remove('show');
  };

  document.getElementById('modal-close')?.addEventListener('click', closeModal);
  document.getElementById('modal-cancel')?.addEventListener('click', closeModal);
  backdrop.addEventListener('click', (e) => {
    if (e.target === backdrop) closeModal();
  });

  document.getElementById('modal-confirm')?.addEventListener('click', () => {
    closeModal();
    callback?.();
  });
}

/**
 * Open add follow-up modal
 */
export async function openFollowupModal(accountId = null, callback = null) {
  const backdrop = document.getElementById('modal-backdrop');
  const title = document.getElementById('modal-title');
  const body = document.getElementById('modal-body');
  const footer = document.getElementById('modal-footer');

  if (!backdrop) return;

  title.textContent = 'Add Follow-up';
  const accounts = accountId ? [] : await api.getAccounts({ sort: 'name' }).catch(() => []);

  body.innerHTML = `
    <form id="followup-form" class="modal-form">
      <div class="form-group">
        <label class="form-label" for="followup-title">Title</label>
        <input
          type="text"
          class="form-input"
          id="followup-title"
          name="title"
          placeholder="e.g., Send proposal to Dr. Smith"
          required
        >
      </div>

      <div class="form-group">
        <label class="form-label" for="followup-notes">Notes (optional)</label>
        <textarea
          class="form-textarea"
          id="followup-notes"
          name="notes"
          rows="3"
          placeholder="Additional context..."
        ></textarea>
      </div>

      <div class="form-group">
        <label class="form-label" for="followup-due">Due Date</label>
        <input
          type="date"
          class="form-input"
          id="followup-due"
          name="dueDate"
        >
      </div>

      ${accountId
        ? `<input type="hidden" name="accountId" value="${accountId}">`
        : `<div class="form-group">
            <label class="form-label" for="followup-account">Account</label>
            <select class="form-input" id="followup-account" name="accountId" required>
              ${accounts.map(a => `<option value="${a.id}">${escapeHtml(a.name)}</option>`).join('')}
            </select>
          </div>`}
    </form>
  `;

  footer.innerHTML = `
    <button class="btn btn-secondary" type="button" id="modal-cancel">Cancel</button>
    <button class="btn btn-primary" type="submit" form="followup-form" id="modal-submit">
      Add Follow-up
    </button>
  `;

  backdrop.classList.add('show');

  const closeModal = () => {
    backdrop.classList.remove('show');
  };

  document.getElementById('modal-close')?.addEventListener('click', closeModal);
  document.getElementById('modal-cancel')?.addEventListener('click', closeModal);
  backdrop.addEventListener('click', (e) => {
    if (e.target === backdrop) closeModal();
  });

  document.getElementById('followup-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    try {
      await store.addFollowup({
        accountId: form.accountId.value,
        title: form.title.value,
        dueDate: form.dueDate?.value || null
      });
      showToast('success', 'Follow-up added');
      closeModal();
      callback?.();
    } catch (err) {
      showToast('error', err.message);
    }
  });
}

export default {
  openInteractionModal,
  openSignalModal,
  openConfirmModal,
  openFollowupModal
};
