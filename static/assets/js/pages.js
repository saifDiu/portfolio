// Inner pages: journal filter + search, article reading aids, tools terminal.
(function () {
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---------- Journal: category chips + search
  var search = document.querySelector('[data-jsearch]');
  var chips = document.querySelectorAll('.fchip[data-cat]');
  if (chips.length) {
    var cat = '';
    var items = document.querySelectorAll('[data-category][data-text]');
    var empty = document.querySelector('.jempty');
    var apply = function () {
      var q = (search && search.value || '').trim().toLowerCase();
      var shown = 0;
      items.forEach(function (el) {
        var ok = (!cat || el.getAttribute('data-category') === cat) && (!q || el.getAttribute('data-text').indexOf(q) !== -1);
        el.hidden = !ok; if (ok) shown++;
      });
      if (empty) empty.hidden = shown > 0;
    };
    chips.forEach(function (c) {
      c.addEventListener('click', function () {
        cat = c.getAttribute('data-cat');
        chips.forEach(function (x) { x.setAttribute('aria-pressed', String(x === c)); });
        apply();
      });
    });
    if (search) search.addEventListener('input', apply);
  }

  // ---------- Article: progress bar, active TOC, code copy, copy link
  var article = document.querySelector('[data-article]');
  if (article) {
    var bar = document.querySelector('.progress span');
    var onScroll = function () {
      var r = article.getBoundingClientRect();
      var total = r.height - window.innerHeight * 0.6;
      var p = Math.min(1, Math.max(0, -r.top / Math.max(1, total)));
      if (bar) bar.style.transform = 'scaleX(' + p + ')';
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    var links = document.querySelectorAll('.toc a');
    if (links.length && 'IntersectionObserver' in window) {
      var byId = {};
      links.forEach(function (a) { byId[a.getAttribute('href').slice(1)] = a; });
      var setActive = function (id) {
        links.forEach(function (a) { a.classList.toggle('is-active', a === byId[id]); });
      };
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) { if (en.isIntersecting) setActive(en.target.id); });
      }, { rootMargin: '0px 0px -70% 0px' });
      article.querySelectorAll('h2[id]').forEach(function (h) { io.observe(h); });
    }

    article.querySelectorAll('pre').forEach(function (pre) {
      var box = document.createElement('div'); box.className = 'codebox';
      pre.parentNode.insertBefore(box, pre); box.appendChild(pre);
      var btn = document.createElement('button'); btn.type = 'button'; btn.className = 'copy'; btn.textContent = 'Copy';
      btn.addEventListener('click', function () {
        navigator.clipboard.writeText(pre.innerText).then(function () {
          btn.textContent = 'Copied ✓'; setTimeout(function () { btn.textContent = 'Copy'; }, 1600);
        });
      });
      box.appendChild(btn);
    });
  }
  document.querySelectorAll('[data-copy-link]').forEach(function (b) {
    b.addEventListener('click', function () {
      navigator.clipboard.writeText(b.getAttribute('data-copy-link')).then(function () {
        var o = b.textContent; b.textContent = 'Link copied ✓'; setTimeout(function () { b.textContent = o; }, 1600);
      });
    });
  });

  // ---------- Tools: type the terminal demo when it scrolls into view
  var typer = document.querySelector('[data-typer]');
  if (typer && !reduce && 'IntersectionObserver' in window) {
    var finalHTML = typer.innerHTML;
    var lines = finalHTML.split('\n');
    typer.innerHTML = '<span class="caret"></span>';
    var started = false;
    var run = function () {
      var first = lines[0], i = 0, out = '';
      var typeCmd = function () {
        if (i <= first.length) {
          typer.innerHTML = first.slice(0, i) + '<span class="caret"></span>'; i++;
          setTimeout(typeCmd, 38);
        } else { out = first; showLines(1); }
      };
      var showLines = function (n) {
        if (n >= lines.length) { typer.innerHTML = finalHTML + '\n<span class="caret"></span>'; return; }
        out += '\n' + lines[n];
        typer.innerHTML = out + '<span class="caret"></span>';
        setTimeout(function () { showLines(n + 1); }, n === 1 ? 450 : 260);
      };
      setTimeout(typeCmd, 400);
    };
    new IntersectionObserver(function (entries, obs) {
      if (entries[0].isIntersecting && !started) { started = true; obs.disconnect(); run(); }
    }, { threshold: 0.4 }).observe(typer);
  }

  // ---------- Tutorials: play YouTube videos in a lightbox
  var vbox = document.querySelector('.vbox');
  if (vbox) {
    var frame = vbox.querySelector('.vbox-frame'), lastFocus = null;
    var close = function () {
      vbox.hidden = true; frame.innerHTML = ''; document.body.style.overflow = '';
      if (lastFocus) lastFocus.focus();
    };
    document.querySelectorAll('[data-video]').forEach(function (a) {
      a.addEventListener('click', function (ev) {
        if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return; // let new-tab clicks through
        ev.preventDefault(); lastFocus = a;
        var id = a.getAttribute('data-video');
        frame.innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id) +
          '?autoplay=1&rel=0" title="' + a.getAttribute('data-title').replace(/"/g, '&quot;') +
          '" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>';
        vbox.querySelector('[data-vtitle]').textContent = a.getAttribute('data-title');
        vbox.querySelector('[data-vlink]').href = a.href;
        vbox.hidden = false; document.body.style.overflow = 'hidden';
        vbox.querySelector('.vbox-close').focus();
      });
    });
    vbox.addEventListener('click', function (ev) { if (ev.target === vbox) close(); });
    vbox.querySelector('.vbox-close').addEventListener('click', close);
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && !vbox.hidden) close(); });
  }

  // ---------- Projects: filter by Odoo area
  var pchips = document.querySelectorAll('[data-tag]');
  if (pchips.length) {
    var cards = document.querySelectorAll('.pcard'), pempty = document.querySelector('.jempty');
    pchips.forEach(function (c) {
      c.addEventListener('click', function () {
        var tag = c.getAttribute('data-tag'), shown = 0;
        pchips.forEach(function (x) { x.setAttribute('aria-pressed', String(x === c)); });
        cards.forEach(function (card) {
          var ok = !tag || card.getAttribute('data-tags').split('|').indexOf(tag) !== -1;
          card.hidden = !ok; if (ok) shown++;
        });
        if (pempty) pempty.hidden = shown > 0;
      });
    });
  }

  // ---------- Case study: highlight the section in view
  var jl = document.querySelectorAll('.cs-jump a');
  if (jl.length && 'IntersectionObserver' in window) {
    var map = {};
    jl.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
    var cio = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) jl.forEach(function (a) { a.classList.toggle('is-active', a === map[en.target.id]); });
      });
    }, { rootMargin: '0px 0px -60% 0px' });
    document.querySelectorAll('.cs-sec[id]').forEach(function (s) { cio.observe(s); });
  }
})();
