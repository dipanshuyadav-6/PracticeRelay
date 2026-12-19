// Load AI panels after the page renders so no page waits on the model (NFR3.1).
async function load(url, target) {
  const el = document.querySelector(target);
  if (!el) return;
  el.innerHTML = '<p class="muted small">Working…</p>';
  try {
    const r = await fetch(url);
    el.innerHTML = r.ok ? await r.text() : '<div class="notice">Could not load this panel.</div>';
  } catch (e) {
    el.innerHTML = '<div class="notice">Could not load this panel.</div>';
  }
}

document.querySelectorAll('[data-fragment]').forEach(el => load(el.dataset.fragment, '#' + el.id));
document.querySelectorAll('[data-autoload]').forEach(b => load(b.dataset.load, b.dataset.target));

document.addEventListener('click', e => {
  const loader = e.target.closest('[data-load]');
  if (loader) { e.preventDefault(); load(loader.dataset.load, loader.dataset.target); }
  const copy = e.target.closest('[data-copy]');
  if (copy) {
    const box = copy.closest('.draft');
    const text = box.querySelector('.draft-subject').value + '\n\n' + box.querySelector('.draft-body').value;
    navigator.clipboard.writeText(text).then(() => { copy.textContent = 'Copied'; });
  }
});
