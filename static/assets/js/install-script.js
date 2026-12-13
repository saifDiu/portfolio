// Odoo install-script generator: a live configurator that runs fully in the browser.
// Sizing rules match the original saifislam.online tool (verified byte-for-byte).
(function () {
  var root = document.querySelector('[data-install-tool]');
  if (!root) return;
  var OS = { ubuntu_24_04: 'Ubuntu 24.04 LTS', ubuntu_22_04: 'Ubuntu 22.04 LTS', debian_12: 'Debian 12', debian_11: 'Debian 11' };
  var form = root.querySelector('form');
  var errorEl = root.querySelector('[data-error]');
  var template = null, script = '', filename = '';

  function mb(n) { return n >= 2048 ? '2GB' : n + 'MB'; }

  function size(cpu, ram, storage) {
    var workers = Math.max(2, cpu * 2);
    var total = workers + 1;
    var odooRam = Math.round(total * 324.8);
    var avail = ram * 1024 - odooRam;
    var maxconn = Math.min(200, Math.max(50, workers * 5 + 20));
    var warnings = [];
    if (storage < 20) warnings.push('Only ' + storage + ' GB free storage — production Odoo installs typically need 40GB+.');
    if (odooRam > ram * 1024 * 0.75) warnings.push(ram + ' GB RAM is tight for ' + total + ' workers (~' + (odooRam / 1024).toFixed(1) + ' GB estimated for Odoo alone) — consider more RAM, or fewer CPU cores to lower the worker count.');
    return {
      workers: workers, cron: 1, total: total, odooRam: odooRam + 'MB', maxconn: maxconn,
      shbuf: Math.max(128, Math.floor(avail / 4)) + 'MB',
      cache: Math.max(256, Math.floor(avail * 0.6)) + 'MB',
      maint: mb(Math.min(2048, Math.max(64, Math.floor(avail * 0.05)))),
      workmem: Math.max(4, Math.floor(avail / (maxconn * 4))) + 'MB',
      swap: ram < 4 ? (ram <= 1 ? '2 GB' : '1 GB') : 'Not needed',
      swapDefault: ram < 4 ? 'y' : 'n',
      swapSize: ram <= 1 || ram >= 4 ? '2 GB' : '1 GB',
      backup: storage < 20 ? 3 : storage < 50 ? 7 : 14,
      warnings: warnings
    };
  }

  function render(tpl, v, os, cpu, ram, storage, s) {
    var vals = {
      V: v, OS_LABEL: OS[os], CPU: cpu, RAM: ram, STORAGE: storage,
      WARNINGS: s.warnings.map(function (w) { return '\n# WARNING: ' + w; }).join(''),
      WORKERS: s.workers, MAXCONN: s.maxconn, SWAPDEF: s.swapDefault, SWAPSIZE: s.swapSize,
      SWAPG: parseInt(s.swapSize, 10), SWAPMB: parseInt(s.swapSize, 10) * 1024, BACKUP: s.backup,
      SHBUF: s.shbuf, CACHE: s.cache, MAINT: s.maint, WORKMEM: s.workmem
    };
    return tpl.replace(/\{\{([A-Z_]+)\}\}/g, function (_, k) { return vals[k]; });
  }

  var KW = 'if|then|else|elif|fi|for|while|until|do|done|case|esac|function|local|declare|return|exit|break|continue|in|select|time|trap|export|readonly|set|unset';
  var TOKEN = new RegExp('"(?:[^"\\\\]|\\\\.)*"|\'(?:[^\'\\\\]|\\\\.)*\'|\\$\\{[^}]*\\}|\\$\\([^)]*\\)|\\$[A-Za-z_][A-Za-z0-9_]*|\\$[0-9@*#?!$-]|\\b(?:' + KW + ')\\b', 'g');
  function esc(s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function highlight(code) {
    return code.split('\n').map(function (line) {
      if (line.trimStart().charAt(0) === '#') return '<span class="c-com">' + esc(line) + '</span>';
      var out = '', last = 0, m; TOKEN.lastIndex = 0;
      while ((m = TOKEN.exec(line)) !== null) {
        var t = m[0], cls = (t[0] === '"' || t[0] === "'") ? 'c-str' : t[0] === '$' ? 'c-var' : 'c-key';
        out += esc(line.slice(last, m.index)) + '<span class="' + cls + '">' + esc(t) + '</span>';
        last = TOKEN.lastIndex;
      }
      return out + esc(line.slice(last));
    }).join('\n');
  }

  var tuneEl = root.querySelector('[data-sum-out]');
  var prev = {};
  function tune(label, value, key) {
    var d = document.createElement('div');
    d.innerHTML = '<span class="lb"></span><span class="vl"></span>';
    d.querySelector('.lb').textContent = label;
    var vl = d.querySelector('.vl'); vl.textContent = value;
    if (prev[key] !== undefined && prev[key] !== value) {
      vl.classList.add('flash'); setTimeout(function () { vl.classList.remove('flash'); }, 700);
    }
    prev[key] = value;
    return d;
  }

  var dl = root.querySelector('[data-download]'), cp = root.querySelector('[data-copy]');
  function update() {
    errorEl.hidden = true;
    var f = form.elements;
    var os = f.os.value, v = f.odoo_version.value;
    var cpu = parseInt(f.cpu_cores.value, 10), ram = parseInt(f.ram_gb.value, 10), storage = parseInt(f.storage_gb.value, 10);
    root.querySelectorAll('[data-preset]').forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-preset') === [cpu, ram, storage].join(',')));
    });
    var valid = OS[os] && /^(17|18|19)$/.test(v) && cpu >= 1 && cpu <= 128 && ram >= 1 && ram <= 1024 && storage >= 5 && storage <= 10000;
    dl.disabled = cp.disabled = !valid;
    if (!valid) {
      errorEl.textContent = 'Please use 1–128 CPU cores, 1–1024 GB RAM and 5–10000 GB storage.'; errorEl.hidden = false; return;
    }
    var s = size(cpu, ram, storage);
    tuneEl.replaceChildren(
      tune('Workers', s.workers + ' + ' + s.cron + ' cron', 'w'),
      tune('Odoo RAM (est.)', s.odooRam, 'r'),
      tune('shared_buffers', s.shbuf, 'sb'),
      tune('Postgres cache', s.cache, 'c'),
      tune('work_mem', s.workmem, 'wm'),
      tune('db_maxconn', String(s.maxconn), 'mc'),
      tune('Swap file', s.swap, 'sw'),
      tune('Backups kept', s.backup + ' days', 'b'));
    var warn = root.querySelector('[data-warn]');
    warn.textContent = s.warnings.map(function (w) { return '⚠ ' + w; }).join('\n');
    warn.hidden = !s.warnings.length;
    filename = 'install_odoo' + v + '.sh';
    root.querySelectorAll('[data-filename]').forEach(function (el) { el.textContent = filename; });
    if (template) {
      script = render(template, v, os, cpu, ram, storage, s);
      root.querySelector('[data-code]').innerHTML = highlight(script);
    }
  }

  form.addEventListener('input', update);
  form.addEventListener('change', update);
  form.addEventListener('submit', function (ev) { ev.preventDefault(); });
  root.querySelectorAll('[data-preset]').forEach(function (b) {
    b.addEventListener('click', function () {
      var p = b.getAttribute('data-preset').split(',');
      form.elements.cpu_cores.value = p[0]; form.elements.ram_gb.value = p[1]; form.elements.storage_gb.value = p[2];
      update();
    });
  });

  var term = root.querySelector('.term-lg'), exp = root.querySelector('[data-expand]');
  exp.addEventListener('click', function () {
    var open = term.classList.toggle('is-open');
    exp.setAttribute('aria-expanded', String(open));
    exp.textContent = open ? 'Collapse' : 'Show full script';
  });

  cp.addEventListener('click', function () {
    navigator.clipboard.writeText(script).then(function () {
      var o = cp.textContent; cp.textContent = '✓ Copied'; setTimeout(function () { cp.textContent = o; }, 1600);
    }, function () { errorEl.textContent = 'Could not copy automatically. Select the script below and copy it.'; errorEl.hidden = false; });
  });
  dl.addEventListener('click', function () {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([script], { type: 'text/x-sh' }));
    a.download = filename; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
    root.querySelector('[data-done]').hidden = false;
  });

  update();
  fetch('/assets/tools/odoo-install-template.sh').then(function (r) {
    if (!r.ok) throw new Error(r.status); return r.text();
  }).then(function (t) { template = t; update(); }).catch(function () {
    errorEl.textContent = 'Could not load the script template. Please refresh and try again.'; errorEl.hidden = false;
  });
})();
