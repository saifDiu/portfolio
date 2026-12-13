// Odoo install-script generator: runs fully in the browser.
// Sizing rules match the original saifislam.online tool.
(function () {
  var root = document.querySelector('[data-install-tool]');
  if (!root) return;
  var OS = { ubuntu_24_04: 'Ubuntu 24.04 LTS', ubuntu_22_04: 'Ubuntu 22.04 LTS', debian_12: 'Debian 12', debian_11: 'Debian 11' };
  var form = root.querySelector('form');
  var steps = root.querySelectorAll('[data-step]');
  var errorEl = root.querySelector('[data-error]');
  var templatePromise = null, script = '', filename = '';

  function show(step) { steps.forEach(function (el) { el.hidden = el.getAttribute('data-step') !== step; }); }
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

  function row(icon, label, value) {
    var d = document.createElement('div'); d.className = 'sum-row';
    d.innerHTML = '<span class="ic" aria-hidden="true"></span><span><span class="lb"></span><span class="vl"></span></span>';
    d.querySelector('.ic').textContent = icon; d.querySelector('.lb').textContent = label; d.querySelector('.vl').textContent = value;
    return d;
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

  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    errorEl.hidden = true;
    var f = form.elements;
    var os = f.os.value, v = f.odoo_version.value;
    var cpu = parseInt(f.cpu_cores.value, 10), ram = parseInt(f.ram_gb.value, 10), storage = parseInt(f.storage_gb.value, 10);
    if (!OS[os] || !/^(17|18|19)$/.test(v) || !(cpu >= 1 && cpu <= 128) || !(ram >= 1 && ram <= 1024) || !(storage >= 5 && storage <= 10000)) {
      errorEl.textContent = 'Please fill in all fields with valid values.'; errorEl.hidden = false; return;
    }
    var s = size(cpu, ram, storage);
    templatePromise = templatePromise || fetch('/assets/tools/odoo-install-template.sh').then(function (r) {
      if (!r.ok) throw new Error(r.status); return r.text();
    });
    templatePromise.then(function (tpl) {
      var vals = {
        V: v, OS_LABEL: OS[os], CPU: cpu, RAM: ram, STORAGE: storage,
        WARNINGS: s.warnings.map(function (w) { return '\n# WARNING: ' + w; }).join(''),
        WORKERS: s.workers, MAXCONN: s.maxconn, SWAPDEF: s.swapDefault, SWAPSIZE: s.swapSize, SWAPG: parseInt(s.swapSize, 10), SWAPMB: parseInt(s.swapSize, 10) * 1024, BACKUP: s.backup,
        SHBUF: s.shbuf, CACHE: s.cache, MAINT: s.maint, WORKMEM: s.workmem
      };
      script = tpl.replace(/\{\{([A-Z_]+)\}\}/g, function (_, k) { return vals[k]; });
      filename = 'install_odoo' + v + '.sh';

      var inp = root.querySelector('[data-sum-in]'), outp = root.querySelector('[data-sum-out]');
      inp.replaceChildren(row('🖥️', 'OS', OS[os]), row('🧩', 'Odoo version', 'Odoo ' + v), row('⚙️', 'CPU', cpu + ' vCPU'), row('🧠', 'RAM', ram + ' GB'), row('💾', 'Storage', storage + ' GB free'));
      outp.replaceChildren(row('🧵', 'Workers', s.workers + ' + ' + s.cron + ' cron (' + s.total + ' total)'), row('📈', 'Estimated Odoo RAM', s.odooRam), row('🐘', 'Postgres shared_buffers', s.shbuf), row('🗃️', 'Postgres cache size', s.cache), row('💤', 'Swap file', s.swap), row('🗄️', 'Backup retention', s.backup + ' days'));
      var warn = root.querySelector('[data-warn]');
      warn.textContent = s.warnings.map(function (w) { return '⚠ ' + w; }).join('\n');
      warn.hidden = !s.warnings.length;
      root.querySelector('[data-code]').innerHTML = highlight(script);
      root.querySelectorAll('[data-filename]').forEach(function (el) { el.textContent = filename; });
      show('preview');
    }).catch(function () {
      errorEl.textContent = 'Could not load the script template. Please refresh and try again.'; errorEl.hidden = false;
    });
  });

  root.querySelector('[data-back]').addEventListener('click', function () { show('form'); });
  root.querySelector('[data-reset]').addEventListener('click', function () { form.reset(); show('form'); });

  var copyBtn = root.querySelector('[data-copy]');
  copyBtn.addEventListener('click', function () {
    navigator.clipboard.writeText(script).then(function () {
      var o = copyBtn.textContent; copyBtn.textContent = '✓ Copied!';
      setTimeout(function () { copyBtn.textContent = o; }, 1800);
    }, function () { alert('Could not copy automatically. Please select the script and copy it manually.'); });
  });

  root.querySelector('[data-download]').addEventListener('click', function () {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([script], { type: 'text/x-sh' }));
    a.download = filename; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
    show('success');
  });
})();
