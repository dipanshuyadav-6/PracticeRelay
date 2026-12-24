/**
 * API Client for PracticeRelay
 * Wraps all backend API calls
 */

const API_BASE = '/api';

/**
 * Base fetch wrapper with error handling
 */
async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;

  const config = {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    },
    ...options
  };

  if (config.body && typeof config.body === 'object') {
    config.body = JSON.stringify(config.body);
  }

  try {
    const response = await fetch(url, config);

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
      throw new APIError(response.status, error.detail || 'Request failed');
    }

    // Handle empty responses
    const text = await response.text();
    return text ? JSON.parse(text) : null;
  } catch (error) {
    if (error instanceof APIError) throw error;
    throw new APIError(0, error.message || 'Network error');
  }
}

/**
 * Custom API Error class
 */
export class APIError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
    this.name = 'APIError';
  }
}

/**
 * API methods organized by resource
 */
export const api = {
  // ==================== Today / Dashboard ====================

  /**
   * Get the Today view with all accounts grouped by attention level
   */
  async getToday() {
    return request('/today');
  },

  async getStatus() {
    return request('/status');
  },

  async getInteractionTimeline(range = '7') {
    return request(`/interactions/timeline?range=${range}`);
  },

  // ==================== Follow-ups (open items) ====================

  async getFollowups() {
    return request('/followups');
  },

  // ==================== Accounts ====================

  /**
   * List all accounts with optional filters
   */
  async getAccounts({ status, q, sort } = {}) {
    const params = new URLSearchParams();
    if (status) params.set('status', status);
    if (q) params.set('q', q);
    if (sort) params.set('sort', sort);

    const queryString = params.toString();
    return request(`/accounts${queryString ? '?' + queryString : ''}`);
  },

  /**
   * Get a single account with contacts and interactions
   */
  async getAccount(accountId) {
    return request(`/accounts/${accountId}`);
  },

  /**
   * Get account brief (attention + signals)
   */
  async getAccountBrief(accountId) {
    return request(`/accounts/${accountId}/brief`);
  },

  /**
   * Get AI insight for an account
   */
  async getAccountInsight(accountId, refresh = false) {
    const params = refresh ? '?refresh=true' : '';
    return request(`/accounts/${accountId}/insight${params}`);
  },

  /**
   * Get AI draft follow-up for an account
   */
  async getAccountDraft(accountId) {
    return request(`/accounts/${accountId}/draft`, { method: 'POST' });
  },

  // ==================== Interactions ====================

  /**
   * Log a new interaction
   */
  async createInteraction(accountId, data) {
    return request(`/accounts/${accountId}/interactions`, {
      method: 'POST',
      body: data
    });
  },

  // ==================== Actions ====================

  /**
   * Record an action (done, snooze, dismiss)
   */
  async recordAction(accountId, action, days = null) {
    return request(`/accounts/${accountId}/actions`, {
      method: 'POST',
      body: { action, days }
    });
  },

  // ==================== Signals ====================

  /**
   * Add a new signal
   */
  async addSignal(accountId, data) {
    return request(`/accounts/${accountId}/signals`, {
      method: 'POST',
      body: data
    });
  },

  /**
   * Update signal status
   */
  async updateSignalStatus(signalId, status) {
    return request(`/signals/${signalId}/status?status=${status}`, {
      method: 'POST'
    });
  },

  // ==================== Ask ====================

  /**
   * Ask a question across all accounts
   */
  async ask(question) {
    const params = new URLSearchParams({ q: question });
    return request(`/ask?${params}`);
  }
};

export default api;
