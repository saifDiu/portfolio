// Every page: course announcement bar (dismissible) + copy-coupon buttons.
(function () {
  document.querySelectorAll('.promo-x').forEach(function (x) {
    x.addEventListener('click', function () {
      try { localStorage.setItem('promo-off', x.getAttribute('data-promo-key')); } catch (e) {}
      document.documentElement.classList.add('promo-off');
    });
  });
  document.querySelectorAll('[data-copy-coupon]').forEach(function (b) {
    b.addEventListener('click', function () {
      var label = b.querySelector('[data-coupon-label]');
      navigator.clipboard.writeText(b.getAttribute('data-copy-coupon')).then(function () {
        if (label) { label.textContent = 'Copied ✓'; setTimeout(function () { label.textContent = 'Copy'; }, 1600); }
      });
    });
  });
})();

// Coupon expiry: after the date, remove coupon-only bits, swap texts, strip couponCode from links.
(function () {
  var marked = document.querySelectorAll('[data-coupon-exp]');
  if (!marked.length) return;
  var exp = Date.parse(marked[0].getAttribute('data-coupon-exp'));
  if (isNaN(exp) || Date.now() < exp) return;
  marked.forEach(function (el) {
    var alt = el.getAttribute('data-coupon-alt');
    if (alt) el.textContent = alt; else el.remove();
  });
  document.querySelectorAll('a[href*="couponCode="]').forEach(function (a) {
    a.href = a.href.replace(/[?&]couponCode=[^&#]*/, function (m) { return m[0] === '?' ? '?' : ''; }).replace('?&', '?').replace(/\?$/, '');
  });
})();

// Mobile menu: toggle, close on link tap, outside tap or Escape.
(function () {
  var hdr = document.querySelector('.site-header'), btn = hdr && hdr.querySelector('.nav-toggle');
  if (!btn) return;
  function set(open) { hdr.classList.toggle('is-open', open); btn.setAttribute('aria-expanded', String(open)); }
  btn.addEventListener('click', function (ev) { ev.stopPropagation(); set(!hdr.classList.contains('is-open')); });
  hdr.querySelectorAll('.site-nav a').forEach(function (a) { a.addEventListener('click', function () { set(false); }); });
  document.addEventListener('click', function (ev) { if (!hdr.contains(ev.target)) set(false); });
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') { set(false); btn.focus(); } });
})();
