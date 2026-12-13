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
