/*
  Navigation for the entry pages.

  Shows a bar at the top and the bottom of each entry with
    - the previous and next entry in the order of the printed lexicon, by their
      Hebrew headword (the left and right arrow keys do the same),
    - Home, the list of the entry's Hebrew letter, the search page, and the same
      entry in the other language.
  - A "Same root" strip under the title line, listing the entries of the same root
    family (data: site/roots-fr.js or roots-en.js, written by
    scripts/build_root_families.py). Proper names are hidden until the reader asks for
    them. Shift + left/right arrow jumps to the previous or next root family.
  Also makes a cross-reference to another entry (<entry onclick="bdbid('BDB123')">
  in the body of an entry) open that entry.

  The bar is built here, in the browser, from site/nav-data.js (written by
  scripts/build_nav_data.py), so the entry files themselves are not changed.
  Without JavaScript the entries still read normally, just without the bar.
*/
(function () {
  'use strict';
  var script = document.currentScript;
  var SITE = script && script.src ? script.src.replace(/[^\/]*$/, '') : '../site/';
  var FR = /\/Entries_fr\//.test(location.pathname);
  var lang = FR ? 'fr' : 'en', other = FR ? 'en' : 'fr';
  var T = FR ? {
    home: 'Accueil', search: 'Rechercher', otherName: 'English', label: 'Navigation',
    prev: 'Entrée précédente', next: 'Entrée suivante',
    hint: 'Flèches gauche et droite : entrée précédente et suivante. Maj + flèches : racine précédente ou suivante',
    root: 'Même racine', names: 'noms propres', more: function (n) { return '+ ' + n + ' autres'; },
    less: 'moins'
  } : {
    home: 'Home', search: 'Search', otherName: 'Français', label: 'Navigation',
    prev: 'Previous entry', next: 'Next entry',
    hint: 'Left and right arrow keys: previous and next entry. Shift + arrows: previous or next root',
    root: 'Same root', names: 'proper names', more: function (n) { return '+ ' + n + ' more'; },
    less: 'fewer'
  };
  var FOLDER = { fr: 'Entries_fr', en: 'Entries' };

  var m = /BDB(\d+)\.html$/.exec(location.pathname);
  var num = m ? parseInt(m[1], 10) : 0;
  // No root families in the Aramaic part (see scripts/build_root_families.py).
  var ROOTS = num < 9264;

  window.BDBNav = {
    set: function (data) { build(data); if (ROOTS) loadRoots(); }
  };

  // ---- Same-root strip ---------------------------------------------------
  var families = null, LIMIT = 12;
  window.BDBRoots = { set: function (f) { families = f; strip(); } };

  function loadRoots() {
    var r = document.createElement('script');
    r.src = SITE + 'roots-' + lang + '.js';
    document.head.appendChild(r);
  }

  function familyIndex() {
    for (var i = 0; i < families.length; i++)
      for (var j = 0; j < families[i].length; j++) if (families[i][j][0] === num) return i;
    return -1;
  }

  function pref(key, val) {
    try { if (val === undefined) return localStorage.getItem(key); localStorage.setItem(key, val); } catch (e) {}
    return null;
  }

  function strip() {
    var fi = familyIndex();
    if (fi < 0 || document.querySelector('.bdbroot')) return;
    var fam = families[fi];
    var showNames = pref('bdb-show-names') === '1', expanded = false;
    var box = document.createElement('div');
    box.className = 'bdbroot';
    box.setAttribute('role', 'group'); box.setAttribute('aria-label', T.root);
    var anchor = document.querySelector('language') || document.querySelector('h1');
    if (!anchor) return;
    anchor.parentNode.insertBefore(box, anchor.nextSibling);

    function draw() {
      var here = null;
      fam.forEach(function (m) { if (m[0] === num) here = m; });
      var nameCount = fam.filter(function (m) { return m[3] && m[0] !== num; }).length;
      var vis = fam.filter(function (m) { return !m[3] || showNames || m[0] === num; });
      var shown = vis;
      if (!expanded && vis.length > LIMIT) {
        shown = vis.filter(function (m, i) { return i < LIMIT || m[0] === num; });
      }
      box.textContent = '';
      var label = document.createElement('span');
      label.className = 'br-label'; label.textContent = T.root;
      box.appendChild(label);
      shown.forEach(function (m) {
        var inner = '<span class="hw" lang="he">' + (m[1] ? esc(m[1]) : 'BDB' + m[0]) + '</span>' +
          (m[2] ? ' <span class="br-gloss">' + esc(m[2]) + '</span>' : '');
        var c;
        if (m[0] === num) {
          c = document.createElement('span'); c.className = 'br-chip br-here';
          c.setAttribute('aria-current', 'page'); c.innerHTML = inner;
        } else {
          c = a('BDB' + m[0] + '.html', inner, 'br-chip');
        }
        box.appendChild(c);
      });
      function button(text, fn, pressed) {
        var b = document.createElement('button');
        b.type = 'button'; b.className = 'br-btn'; b.textContent = text;
        if (pressed !== undefined) b.setAttribute('aria-pressed', pressed ? 'true' : 'false');
        b.addEventListener('click', fn);
        box.appendChild(b);
      }
      if (vis.length > LIMIT) {
        button(expanded ? T.less : T.more(vis.length - shown.length), function () { expanded = !expanded; draw(); });
      }
      if (nameCount) {
        button(T.names + ' (' + nameCount + ')', function () {
          showNames = !showNames; pref('bdb-show-names', showNames ? '1' : '0'); draw();
        }, showNames);
      }
      if (vis.length < 2 && !nameCount) box.style.display = 'none'; else box.style.display = '';
    }
    draw();
  }

  // Shift + arrow: first entry of the previous or next family in the print.
  function goFamily(dir) {
    if (!families) return;
    var fi = familyIndex(), first = fi >= 0 ? families[fi][0][0] : num, target = null, i;
    if (dir < 0) { for (i = families.length - 1; i >= 0; i--) if (families[i][0][0] < first) { target = families[i][0][0]; break; } }
    else { for (i = 0; i < families.length; i++) if (families[i][0][0] > first) { target = families[i][0][0]; break; } }
    if (target) location.href = 'BDB' + target + '.html';
  }

  // ---- Letter headings and the Aramaic introduction ------------------------
  // The first file of a letter opens with the letter in large type. Mark it as a
  // section heading, and mark the word that follows as the headword. Text above
  // the letter (only in BDB9264: the introduction to the Aramaic section) is set
  // off as a preface, reachable at BDB9264.html#intro.
  function letterOpening() {
    var big = null, bigs = document.querySelectorAll('body > p > bdbheb > big');
    for (var i = 0; i < bigs.length && !big; i++)
      if (/^(.)(,?\1)?$/.test(bigs[i].textContent.replace(/[^\u05d0-\u05ea,]/g, ''))) big = bigs[i];   // ת,תּ too
    if (!big) return;
    var letterP = big.parentNode.parentNode;
    letterP.className = 'bdb-letter';

    var after = [], n = letterP.nextElementSibling;
    for (; n; n = n.nextElementSibling) if (n.tagName === 'P' && n.querySelector('bdbheb, bdbarc')) after.push(n);
    var main = after.filter(function (p) { return p.querySelector('pos'); })[0] || after[0];
    var word = main && main.querySelector(':scope > bdbheb, :scope > bdbarc');
    if (word) word.classList.add('bdb-hw');

    var lang = document.querySelector('body > language');
    if (!lang) return;
    var before = [];
    for (n = lang.nextSibling; n && n !== letterP; n = n.nextSibling) before.push(n);
    if (!before.some(function (x) { return x.textContent.trim(); })) return;
    var box = document.createElement('div');
    box.className = 'bdb-preface';
    box.id = 'intro';
    var title = document.createElement('h2');
    title.textContent = FR ? 'Introduction à l’araméen biblique' : 'Introduction to Biblical Aramaic';
    box.appendChild(title);
    before.forEach(function (x) { box.appendChild(x); });
    document.body.insertBefore(box, letterP);
    if (location.hash === '#intro') box.scrollIntoView();
  }
  letterOpening();

  function a(href, html, cls, rel) {
    var e = document.createElement('a');
    e.href = href; e.innerHTML = html;
    if (cls) e.className = cls;
    if (rel) e.rel = rel;
    return e;
  }
  function esc(s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function hw(row) {
    return '<span class="hw" lang="he">' + (row[1] ? esc(row[1]) : 'BDB' + row[0]) + '</span>';
  }
  function find(rows, n) {
    var lo = 0, hi = rows.length - 1;
    while (lo <= hi) {
      var mid = (lo + hi) >> 1;
      if (rows[mid][0] === n) return mid;
      if (rows[mid][0] < n) lo = mid + 1; else hi = mid - 1;
    }
    return -1;
  }
  function stepLink(row, kind) {
    var arrow = kind === 'prev' ? '←' : '→';
    if (!row) {
      var off = document.createElement('span');
      off.className = 'bn-step bn-off'; off.textContent = arrow; off.setAttribute('aria-hidden', 'true');
      return off;
    }
    var link = a('BDB' + row[0] + '.html', kind === 'prev' ? arrow + ' ' + hw(row) : hw(row) + ' ' + arrow, 'bn-step', kind);
    link.title = T[kind];
    return link;
  }

  function build(data) {
    var rows = data[lang], i = find(rows, num);
    if (i < 0 || document.querySelector('.bdbnav')) return;
    var row = rows[i], prev = rows[i - 1] || null, next = rows[i + 1] || null;
    var letter = data.letters[row[2]];
    var inOther = find(data[other], num) >= 0;

    function bar(foot) {
      var nav = document.createElement('nav');
      nav.className = 'bdbnav' + (foot ? ' bdbnav-foot' : '');
      nav.setAttribute('aria-label', T.label);
      nav.appendChild(stepLink(prev, 'prev'));
      if (!foot) {
        var mid = document.createElement('span');
        mid.className = 'bn-mid';
        mid.appendChild(a(FR ? SITE + '../index.html' : SITE + 'index_en.html', T.home));
        mid.appendChild(a(SITE + 'index_' + lang + '_' + letter[2] + '.html',
          (letter[0] ? '<span class="hw" lang="he">' + letter[0] + '</span> ' : '') + esc(letter[1])));
        mid.appendChild(a(SITE + 'index_' + lang + '_all.html', T.search));
        if (inOther) {
          var o = a(SITE + '../' + FOLDER[other] + '/BDB' + num + '.html' + location.hash, T.otherName);
          o.lang = other; o.hreflang = other;
          mid.appendChild(o);
        }
        nav.appendChild(mid);
      }
      nav.appendChild(stepLink(next, 'next'));
      if (!foot) {
        var hint = document.createElement('span');
        hint.className = 'bn-hint'; hint.textContent = ROOTS ? T.hint : T.hint.split('. ')[0];
        nav.appendChild(hint);
      }
      return nav;
    }
    document.body.insertBefore(bar(false), document.body.firstChild);
    document.body.appendChild(bar(true));
  }

  function load() {
    var s = document.createElement('script');
    s.src = SITE + 'nav-data.js';
    document.head.appendChild(s);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', load); else load();

  function go(rel) {
    var link = document.querySelector('.bdbnav a[rel="' + rel + '"]');
    if (link) location.href = link.href;
  }

  document.addEventListener('keydown', function (e) {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    if (e.ctrlKey || e.altKey || e.metaKey || e.defaultPrevented) return;
    var t = e.target, tag = t && t.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable)) return;
    if (t && t.closest && t.closest('#bdb-pane')) return;
    if (e.shiftKey) { goFamily(e.key === 'ArrowLeft' ? -1 : 1); return; }
    go(e.key === 'ArrowLeft' ? 'prev' : 'next');
  });

  document.addEventListener('click', function (e) {
    var n = e.target;
    while (n && n !== document) {
      if (n.nodeType === 1 && n.tagName === 'ENTRY' && !n.closest('h1')) {
        var mm = /^bdbid\('(BDB\d+)'\)/.exec(n.getAttribute('onclick') || '');
        if (mm) location.href = mm[1] + '.html';
        return;
      }
      n = n.parentNode;
    }
  });
})();
