// Project-brief form: no backend. It composes an email in the visitor's mail app.
(function () {
  var form = document.querySelector('form[data-brief]');
  if (!form) return;
  var to = form.getAttribute('data-to');
  var ON = { border: '1.5px solid #18211C', background: '#18211C', color: '#EEF0E9' };
  var OFF = { border: '1.5px solid #B9C2B3', background: 'transparent', color: '#18211C' };

  form.querySelectorAll('[data-chip]').forEach(function (chip) {
    chip.addEventListener('click', function () {
      var on = chip.getAttribute('aria-pressed') !== 'true';
      chip.setAttribute('aria-pressed', String(on));
      Object.assign(chip.style, on ? ON : OFF);
    });
  });

  var formPart = form.querySelector('[data-brief-form]');
  var sentPart = form.querySelector('[data-brief-sent]');
  var errorEl = form.querySelector('[data-brief-error]');

  function fail(msg, field) {
    errorEl.textContent = msg;
    errorEl.hidden = false;
    if (field) field.focus();
  }

  form.querySelector('[data-brief-send]').addEventListener('click', function () {
    var f = form.elements;
    var name = f.name.value.trim(), email = f.email.value.trim();
    if (!name) return fail('Please add your name.', f.name);
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return fail('Please add a valid email so I can reply.', f.email);
    errorEl.hidden = true;

    var needs = Array.prototype.filter.call(form.querySelectorAll('[data-chip]'), function (c) {
      return c.getAttribute('aria-pressed') === 'true';
    }).map(function (c) { return c.getAttribute('data-chip'); });
    var company = f.company.value.trim();
    var body = [
      'Hi Saif,', '',
      'What I need: ' + (needs.join(', ') || 'Not sure yet'),
      'When to start: ' + f.start.value, '',
      f.details.value.trim() || '(No details yet)', '',
      '—', name, company, email
    ].filter(function (l, i, a) { return l !== '' || a[i - 1] !== ''; }).join('\n');
    var subject = 'Project brief' + (company ? ' — ' + company : ' — ' + name);
    window.location.href = 'mailto:' + to + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);

    formPart.hidden = true;
    sentPart.hidden = false;
  });

  form.querySelector('[data-brief-reset]').addEventListener('click', function () {
    form.reset();
    sentPart.hidden = true;
    formPart.hidden = false;
  });
})();

// Home · 01 "The last 12 months": day / night switch, timeline draw, stat count-up.
(function () {
  var sec = document.querySelector('.yr');
  if (!sec) return;
  var btns = sec.querySelectorAll('[data-mode-btn]');
  btns.forEach(function (b) {
    b.addEventListener('click', function () {
      var mode = b.getAttribute('data-mode-btn');
      sec.setAttribute('data-mode', mode);
      btns.forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
    });
  });

  // Clicking the dimmed lane switches to it.
  sec.querySelectorAll('.yr-lane').forEach(function (lane) {
    lane.addEventListener('click', function () {
      var mode = lane.getAttribute('data-lane');
      if (sec.getAttribute('data-mode') !== mode) sec.querySelector('[data-mode-btn="' + mode + '"]').click();
    });
  });

  // Stagger: each timeline step (dot, line, text) waits for the one above it.
  var STEP = 320;
  sec.querySelectorAll('.yr-dot').forEach(function (el, i) { el.style.setProperty('--d', 150 + i * STEP); });
  sec.querySelectorAll('.yr-line').forEach(function (el, i) { el.style.setProperty('--d', 200 + i * STEP); });
  sec.querySelectorAll('.yr-item').forEach(function (el, i) { el.style.setProperty('--d', 120 + i * STEP); });
  sec.querySelectorAll('.yr-pill').forEach(function (el, i) { el.style.setProperty('--p', i); });

  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function countUp() {
    if (reduce) return;
    sec.querySelectorAll('[data-count]').forEach(function (el, i) {
      var end = +el.getAttribute('data-count'), start = null, dur = 1400, delay = i * 120;
      el.textContent = '0+';
      function tick(ts) {
        if (start === null) start = ts + delay;
        var p = Math.min(1, Math.max(0, (ts - start) / dur));
        el.textContent = Math.round(end * (1 - Math.pow(1 - p, 3))) + '+';
        if (p < 1) requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    });
  }

  if (!('IntersectionObserver' in window)) { sec.classList.add('is-in'); return; }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (!en.isIntersecting) return;
      sec.classList.add('is-in');
      io.disconnect();
    });
  }, { threshold: 0.2 });
  io.observe(sec);
  var statsSeen = new IntersectionObserver(function (entries) {
    if (entries[0].isIntersecting) { countUp(); statsSeen.disconnect(); }
  }, { threshold: 0.6 });
  var stats = sec.querySelector('.yr-stats');
  if (stats) statsSeen.observe(stats);
})();
