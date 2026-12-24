/**
 * SVG Chart components for PracticeRelay
 * No external dependencies - pure SVG rendering
 */

/**
 * Render a donut chart
 * @param {string} containerId - ID of the SVG element
 * @param {Array} data - Array of {label, value, color}
 */
export function renderDonutChart(containerId, data) {
  const svg = document.getElementById(containerId);
  if (!svg) return;

  const total = data.reduce((sum, d) => sum + d.value, 0);
  if (total === 0) {
    svg.innerHTML = `
      <circle cx="50" cy="50" r="35" fill="none" stroke="var(--color-border)" stroke-width="10"/>
      <text x="50" y="50" text-anchor="middle" dominant-baseline="middle" fill="var(--color-text-muted)" font-size="8">No data</text>
    `;
    return;
  }

  const radius = 35;
  const strokeWidth = 10;
  const circumference = 2 * Math.PI * radius;
  let offset = 0;

  const paths = data.map((item, i) => {
    const percentage = item.value / total;
    const dashLength = percentage * circumference;
    const dashOffset = offset;
    offset += dashLength;

    // Create arc path
    const path = `
      <circle
        cx="50"
        cy="50"
        r="${radius}"
        fill="none"
        stroke="${item.color}"
        stroke-width="${strokeWidth}"
        stroke-dasharray="${dashLength} ${circumference - dashLength}"
        stroke-dashoffset="${-dashOffset}"
        transform="rotate(-90 50 50)"
        style="transition: stroke-dasharray 0.5s ease, stroke-dashoffset 0.5s ease;"
        data-label="${item.label}"
        data-value="${item.value}"
        data-percentage="${Math.round(percentage * 100)}"
      >
        <title>${item.label}: ${item.value} (${Math.round(percentage * 100)}%)</title>
      </circle>
    `;
    return path;
  });

  svg.innerHTML = paths.join('');

  // Add hover effects
  svg.querySelectorAll('circle').forEach(circle => {
    circle.addEventListener('mouseenter', (e) => {
      e.target.style.strokeWidth = strokeWidth + 3;
      e.target.style.filter = 'brightness(0.9)';
    });
    circle.addEventListener('mouseleave', (e) => {
      e.target.style.strokeWidth = strokeWidth;
      e.target.style.filter = 'none';
    });
  });
}

/**
 * Render a bar chart as HTML
 * @param {Array} data - Array of {label, value}
 * @returns {string} HTML string
 */
export function renderBarChart(data) {
  if (!data || data.length === 0) {
    return `
      <div class="empty-state" style="padding: var(--space-6);">
        <p class="text-muted text-sm">No activity data</p>
      </div>
    `;
  }

  const maxValue = Math.max(...data.map(d => d.value), 1);
  const chartHeight = 100; // pixels

  return `
    <div class="bar-chart">
      ${data.map(d => {
        const height = Math.max((d.value / maxValue) * chartHeight, 4);
        return `
          <div class="bar-chart-col">
            <div
              class="bar-chart-bar"
              style="height: ${height}px;"
              data-tooltip="${d.label}: ${d.value}"
              title="${d.label}: ${d.value}"
            ></div>
            <span class="bar-chart-label">${d.label}</span>
          </div>
        `;
      }).join('')}
    </div>
  `;
}

/**
 * Render an area chart as HTML/SVG
 * @param {Array} data - Array of {label, value}
 * @returns {string} HTML string with SVG
 */
export function renderAreaChart(data) {
  if (!data || data.length === 0) {
    return `
      <div class="empty-state" style="padding: var(--space-6);">
        <p class="text-muted text-sm">No activity data</p>
      </div>
    `;
  }

  const width = 600;
  const height = 180;
  const padding = { top: 20, right: 20, bottom: 30, left: 40 };
  const chartWidth = width - padding.left - padding.right;
  const chartHeight = height - padding.top - padding.bottom;

  const peak = Math.max(...data.map(d => d.value), 1);
  // Whole-number axis: interaction counts are never fractional
  const step = Math.max(1, Math.ceil(peak / 4));
  const maxValue = Math.ceil(peak / step) * step;
  const ticks = [];
  for (let v = 0; v <= maxValue; v += step) ticks.push(v);

  // Calculate points for line and area
  const points = data.map((d, i) => {
    const x = padding.left + (i / (data.length - 1)) * chartWidth;
    const y = padding.top + chartHeight - (d.value / maxValue) * chartHeight;
    return { x, y, value: d.value, label: d.label };
  });

  // Create line path
  const linePath = points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ');

  // Create area path
  const areaPath = `
    M ${padding.left} ${padding.top + chartHeight}
    ${points.map(p => `L ${p.x} ${p.y}`).join(' ')}
    L ${padding.left + chartWidth} ${padding.top + chartHeight}
    Z
  `;

  // Create horizontal grid lines (whole numbers only)
  const gridLines = ticks.map(value => {
    const y = padding.top + chartHeight - (value / maxValue) * chartHeight;
    return `
      <line x1="${padding.left}" y1="${y}" x2="${width - padding.right}" y2="${y}"
            stroke="var(--border-light)" stroke-width="1"/>
      <text x="${padding.left - 8}" y="${y}" text-anchor="end" dominant-baseline="middle"
            fill="var(--text-muted)" font-size="10">${value}</text>
    `;
  }).join('');

  // Create x-axis labels (thinned so long ranges stay readable)
  const labelEvery = Math.max(1, Math.ceil(data.length / 8));
  const xLabels = points.map((p, i) => (i % labelEvery === 0) ? `
    <text x="${p.x}" y="${height - 8}" text-anchor="middle" fill="var(--text-muted)" font-size="11">
      ${p.label}
    </text>
  ` : '').join('');

  // Visible points plus a larger invisible hit target so hover is easy
  const dataPoints = points.map((p, i) => `
    <circle class="chart-point" cx="${p.x}" cy="${p.y}" r="4" fill="var(--blue-500)"
            stroke="var(--surface)" stroke-width="2"/>
    <circle class="chart-hit" cx="${p.x}" cy="${p.y}" r="14" fill="transparent"
            data-index="${i}" data-tip="${(data[i].tooltip || `${p.label}: ${p.value}`).replace(/"/g, '&quot;')}"
            data-value="${p.value}"/>
  `).join('');

  return `
    <svg viewBox="0 0 ${width} ${height}" style="width: 100%; height: 100%;">
      <defs>
        <linearGradient id="areaGradient" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" style="stop-color: var(--blue-300); stop-opacity: 0.4"/>
          <stop offset="100%" style="stop-color: var(--blue-300); stop-opacity: 0.05"/>
        </linearGradient>
      </defs>

      <!-- Grid lines -->
      ${gridLines}

      <!-- Area fill -->
      <path d="${areaPath}" fill="url(#areaGradient)"/>

      <!-- Line -->
      <path d="${linePath}" fill="none" stroke="var(--blue-500)" stroke-width="2.5"
            stroke-linecap="round" stroke-linejoin="round"/>

      <!-- Data points -->
      ${dataPoints}

      <!-- X-axis labels -->
      ${xLabels}
    </svg>
  `;
}

/**
 * Render a simple line sparkline
 * @param {string} containerId - ID of the SVG element
 * @param {Array} data - Array of numeric values
 * @param {Object} options - Options {color, width, height}
 */
export function renderSparkline(containerId, data, options = {}) {
  const svg = document.getElementById(containerId);
  if (!svg || !data || data.length < 2) return;

  const {
    color = 'var(--color-primary)',
    width = 100,
    height = 30,
    strokeWidth = 2
  } = options;

  const max = Math.max(...data);
  const min = Math.min(...data);
  const range = max - min || 1;

  const points = data.map((value, i) => {
    const x = (i / (data.length - 1)) * width;
    const y = height - ((value - min) / range) * height;
    return `${x},${y}`;
  });

  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.innerHTML = `
    <polyline
      points="${points.join(' ')}"
      fill="none"
      stroke="${color}"
      stroke-width="${strokeWidth}"
      stroke-linecap="round"
      stroke-linejoin="round"
    />
    <circle
      cx="${width}"
      cy="${height - ((data[data.length - 1] - min) / range) * height}"
      r="3"
      fill="${color}"
    />
  `;
}

/**
 * Render a simple progress bar
 * @param {number} value - Current value
 * @param {number} max - Maximum value
 * @param {Object} options - Options {color, height, showLabel}
 * @returns {string} HTML string
 */
export function renderProgressBar(value, max, options = {}) {
  const {
    color = 'var(--color-primary)',
    height = 8,
    showLabel = false,
    bgColor = 'var(--color-bg-muted)'
  } = options;

  const percentage = Math.min(100, Math.max(0, (value / max) * 100));

  return `
    <div class="progress-bar" style="height: ${height}px; background: ${bgColor}; border-radius: ${height / 2}px; overflow: hidden;">
      <div
        class="progress-bar-fill"
        style="width: ${percentage}%; height: 100%; background: ${color}; border-radius: ${height / 2}px; transition: width 0.3s ease;"
      ></div>
    </div>
    ${showLabel ? `<span class="progress-label text-xs text-muted">${Math.round(percentage)}%</span>` : ''}
  `;
}

/**
 * Render a horizontal stacked bar
 * @param {Array} data - Array of {label, value, color}
 * @param {Object} options - Options {height}
 * @returns {string} HTML string
 */
export function renderStackedBar(data, options = {}) {
  const { height = 12 } = options;
  const total = data.reduce((sum, d) => sum + d.value, 0);

  if (total === 0) {
    return `<div style="height: ${height}px; background: var(--color-bg-muted); border-radius: ${height / 2}px;"></div>`;
  }

  const segments = data.map(d => {
    const width = (d.value / total) * 100;
    return `
      <div
        style="width: ${width}%; height: 100%; background: ${d.color};"
        title="${d.label}: ${d.value}"
      ></div>
    `;
  }).join('');

  return `
    <div style="display: flex; height: ${height}px; border-radius: ${height / 2}px; overflow: hidden;">
      ${segments}
    </div>
  `;
}

export default {
  renderDonutChart,
  renderBarChart,
  renderAreaChart,
  renderSparkline,
  renderProgressBar,
  renderStackedBar
};
