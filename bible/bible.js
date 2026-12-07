/*
  Verse pane for the BDB entry pages.

  Clicking a Bible reference opens a pane at the bottom of the window with the
  Hebrew text of the verse (Open Scriptures Hebrew Bible, the Westminster Leningrad
  Codex, CC BY 4.0). The pane stays open, showing the same verse, until the reader
  clicks another reference or closes it (the x button or the Escape key). It does
  not close when the reader clicks elsewhere or scrolls. It does not carry over to
  other entries.

  The text is in one small file per book (Gen.js, Exod.js ...), loaded on first use
  with a plain <script> tag, so it also works when the pages are opened from a local
  folder. Built by scripts/build_bible_data.py. Each verse is [text, lemmas]: the
  lemmas are OSHB Strong's numbers, one per word, used to mark the words of the
  entry's own lexeme (the numbers in the entry's title line) in any inflected form.

  A link such as entry.html#v=Gen.44.19 (or #v=Gen.44.19-21) opens the pane on load.
*/
(function () {
  'use strict';

  var script = document.currentScript;
  var BASE = script && script.src ? script.src.replace(/[^\/]*$/, '') : '../bible/';
  var BOOKS = ['Gen', 'Exod', 'Lev', 'Num', 'Deut', 'Josh', 'Judg', 'Ruth', '1Sam', '2Sam',
    '1Kgs', '2Kgs', '1Chr', '2Chr', 'Ezra', 'Neh', 'Esth', 'Job', 'Ps', 'Prov', 'Eccl',
    'Song', 'Isa', 'Jer', 'Lam', 'Ezek', 'Dan', 'Hos', 'Joel', 'Amos', 'Obad', 'Jonah',
    'Mic', 'Nah', 'Hab', 'Zeph', 'Hag', 'Zech', 'Mal'];
  var MAX_VERSES = 8;
  var FR = /\/Entries_fr\//.test(location.pathname);
  var T = FR ? {
    close: 'Fermer', prev: 'Verset précédent', next: 'Verset suivant',
    noBook: 'Le texte hébreu n’est pas disponible pour ce livre.',
    noVerse: 'Ce verset n’existe pas dans le texte hébreu : la référence du lexique est peut-être erronée.',
    loading: 'Chargement…', failed: 'Impossible de charger le texte.',
    credit: 'Texte hébreu : Open Scriptures Hebrew Bible (Codex de Léningrad), CC BY 4.0',
    label: 'Verset biblique'
  } : {
    close: 'Close', prev: 'Previous verse', next: 'Next verse',
    noBook: 'The Hebrew text is not available for this book.',
    noVerse: 'This verse does not exist in the Hebrew text: the reference in the lexicon may be wrong.',
    loading: 'Loading…', failed: 'Could not load the text.',
    credit: 'Hebrew text: Open Scriptures Hebrew Bible (Westminster Leningrad Codex), CC BY 4.0',
    label: 'Bible verse'
  };

  // ---- Data store -------------------------------------------------------
  var store = {}, waiting = {};
  window.BDBBible = {
    add: function (book, chapters) {
      store[book] = chapters;
      (waiting[book] || []).forEach(function (f) { f(true); });
      waiting[book] = null;
    }
  };

  function load(book, done) {
    if (store[book]) return done(true);
    if (waiting[book]) return waiting[book].push(done);
    waiting[book] = [done];
    var s = document.createElement('script');
    s.src = BASE + book + '.js';
    s.onerror = function () {
      var w = waiting[book] || []; waiting[book] = null;
      w.forEach(function (f) { f(false); });
    };
    document.head.appendChild(s);
  }

  // The entry pages call these from onclick attributes that came with the data.
  // Clicks are handled below; these only keep the console quiet.
  window.bcv = window.bdbid = window.sn = window.bdbabb = function () {};

  // ---- Helpers ----------------------------------------------------------
  var FINALS = { 'ך': 'כ', 'ם': 'מ', 'ן': 'נ', 'ף': 'פ', 'ץ': 'צ' };
  function skeleton(w) {
    return w.replace(/[^א-ת]/g, '').replace(/[ךםןףץ]/g,
      function (c) { return FINALS[c]; });
  }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function escapeHtml(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  // The Hebrew word to point out in the verse: the word cited just before the
  // reference, or else the headword of the entry.
  function targetWord(refEl) {
    var n = refEl, steps = 0;
    while (n && steps < 8) {
      n = n.previousElementSibling; steps++;
      if (n && /^(BDBHEB|BDBARC)$/i.test(n.tagName)) {
        var s = skeleton(n.textContent);
        if (s.length >= 2) return s;
      }
      if (n && /^REF$/i.test(n.tagName)) break;
    }
    var h = document.querySelector('language + p > bdbheb, language + p > bdbarc');
    return h ? skeleton(h.textContent) : '';
  }

  // The Strong's numbers of the entry (from its title line), for matching by lemma.
  function entryNumbers() {
    var out = {}, n = 0;
    Array.prototype.forEach.call(document.querySelectorAll('h1 entry'), function (e) {
      var m = /^sn\('H(\d+)/.exec(e.getAttribute('onclick') || '');
      if (m) { out[m[1]] = true; n++; }
    });
    return n ? out : null;
  }

  // One verse as HTML. Words whose OSHB lemma is one of the entry's numbers are marked,
  // whatever their inflection. When the verse has no such word (or the entry has no
  // number) the cited word is looked for by its consonants instead.
  function verseHtml(text, lemmas, target, nums) {
    var parts = text.split(/(\[[^\]]*\]| |־)/), lem = (lemmas || '').split(' '), i = 0, tokens = [];
    parts.forEach(function (p) {
      if (p === ' ' || p === '־' || p === '' || p === '׃') { tokens.push(null); return; }
      var ls = (lem[i++] || '-').split('+'), hit = false;
      if (nums) ls.forEach(function (l) { if (nums[l]) hit = true; });
      tokens.push(hit);
    });
    var byLemma = tokens.indexOf(true) >= 0;
    return parts.map(function (p, k) {
      if (tokens[k] === null) return p;
      var isQere = p.charAt(0) === '[', hit = tokens[k];
      if (!byLemma) {
        var sk = skeleton(p);
        hit = !!(target && sk && (sk === target || (target.length >= 3 && sk.indexOf(target) >= 0)));
      }
      var cls = (isQere ? 'bp-qere' : '') + (hit ? ' bp-hit' : '');
      return cls ? '<span class="' + cls.trim() + '">' + escapeHtml(p) + '</span>' : escapeHtml(p);
    }).join('');
  }

  // ---- The pane ---------------------------------------------------------
  var pane, titleEl, textEl, prevBtn, nextBtn, state = null;

  var CSS = '' +
    '#bdb-pane{position:fixed;left:0;right:0;bottom:0;z-index:1000;box-sizing:border-box;' +
    'background:var(--tint,#f1eee6);color:var(--ink,#1d2126);border-top:1px solid var(--rule,#d8d3c6);' +
    'box-shadow:0 -6px 18px rgba(0,0,0,.10);max-height:38vh;display:flex;flex-direction:column;' +
    'font-family:system-ui,-apple-system,"Segoe UI",sans-serif;transform:translateY(100%);transition:transform .16s ease-out}' +
    '#bdb-pane.bp-open{transform:none}' +
    '@media (prefers-reduced-motion:reduce){#bdb-pane{transition:none}}' +
    '#bdb-pane .bp-inner{box-sizing:border-box;width:100%;max-width:46rem;margin:0 auto;padding:.45rem 1.25rem .55rem;' +
    'display:flex;flex-direction:column;min-height:0}' +
    '#bdb-pane .bp-bar{display:flex;align-items:center;gap:.4rem;font-size:.8rem}' +
    '#bdb-pane .bp-title{flex:1;font-weight:700;letter-spacing:.02em;color:var(--link,#2a6db0);unicode-bidi:isolate}' +
    '#bdb-pane button{font:inherit;line-height:1;min-width:1.9rem;height:1.9rem;border:1px solid var(--rule,#d8d3c6);' +
    'border-radius:.35rem;background:var(--paper,#fbfaf6);color:var(--ink,#1d2126);cursor:pointer;padding:0 .4rem}' +
    '#bdb-pane button:hover:not([disabled]){border-color:var(--accent,#1f4e79)}' +
    '#bdb-pane button[disabled]{opacity:.35;cursor:default}' +
    '#bdb-pane .bp-text{overflow:auto;margin:.35rem 0 .2rem;direction:rtl;text-align:right;' +
    'font-family:var(--hebrew,"SBL Hebrew","Ezra SIL","Cardo","Arial Hebrew Scholar","Times New Roman",serif);' +
    'font-size:1.5rem;line-height:1.85}' +
    '#bdb-pane .bp-v{display:block}' +
    '#bdb-pane .bp-n{font-family:system-ui,-apple-system,sans-serif;font-size:.62em;color:var(--muted,#6a6f76);' +
    'direction:ltr;unicode-bidi:isolate;margin-left:.45em;vertical-align:.45em}' +
    '#bdb-pane .bp-qere{font-size:.8em;color:var(--muted,#6a6f76)}' +
    '#bdb-pane .bp-hit{background:var(--mark,rgba(42,109,176,.2));border-radius:.2em}' +
    '#bdb-pane .bp-msg{direction:ltr;text-align:left;font-family:system-ui,-apple-system,sans-serif;font-size:.95rem;' +
    'color:var(--muted,#6a6f76);margin:.5rem 0}' +
    '#bdb-pane .bp-foot{font-size:.68rem;color:var(--faint,#9a9ea4)}' +
    '#bdb-pane .bp-foot a{color:inherit}' +
    'body.bp-padded{padding-bottom:calc(var(--bp-h,0px) + 1rem)!important}' +
    'ref[role=button]{cursor:pointer}ref[role=button]:hover{text-decoration:underline;text-decoration-style:dotted}' +
    'ref[role=button]:focus-visible{outline:2px solid var(--link,#2a6db0);outline-offset:1px;border-radius:.15em}';

  function build() {
    if (pane) return;
    pane = el('div'); pane.id = 'bdb-pane'; pane.setAttribute('role', 'region'); pane.setAttribute('aria-label', T.label);
    var inner = el('div', 'bp-inner'), bar = el('div', 'bp-bar');
    titleEl = el('span', 'bp-title'); titleEl.dir = 'ltr';
    prevBtn = el('button', '', '◀'); prevBtn.title = T.prev; prevBtn.setAttribute('aria-label', T.prev); prevBtn.type = 'button';
    nextBtn = el('button', '', '▶'); nextBtn.title = T.next; nextBtn.setAttribute('aria-label', T.next); nextBtn.type = 'button';
    var closeBtn = el('button', '', '×'); closeBtn.title = T.close; closeBtn.setAttribute('aria-label', T.close); closeBtn.type = 'button';
    closeBtn.style.fontSize = '1.15rem';
    bar.appendChild(titleEl); bar.appendChild(prevBtn); bar.appendChild(nextBtn); bar.appendChild(closeBtn);
    textEl = el('div', 'bp-text'); textEl.lang = 'he'; textEl.dir = 'rtl';
    var foot = el('div', 'bp-foot');
    foot.innerHTML = escapeHtml(T.credit).replace('Open Scriptures Hebrew Bible',
      '<a href="https://github.com/openscriptures/morphhb" target="_blank" rel="noopener">Open Scriptures Hebrew Bible</a>');
    inner.appendChild(bar); inner.appendChild(textEl); inner.appendChild(foot); pane.appendChild(inner);
    document.body.appendChild(pane);
    closeBtn.addEventListener('click', close);
    prevBtn.addEventListener('click', function () { step(-1); });
    nextBtn.addEventListener('click', function () { step(1); });
    window.addEventListener('resize', pad);
  }

  function pad() {
    if (!pane || !state) return;
    document.body.classList.add('bp-padded');
    document.body.style.setProperty('--bp-h', pane.offsetHeight + 'px');
  }

  function close() {
    state = null;
    if (!pane) return;
    pane.classList.remove('bp-open');
    document.body.classList.remove('bp-padded');
  }

  function label(s) {
    var r = s.book + ' ' + s.c1 + ':' + s.v1;
    if (s.c2 !== s.c1) r += '–' + s.c2 + ':' + s.v2; else if (s.v2 !== s.v1) r += '–' + s.v2;
    return r;
  }

  // Verses of a reference, in order, as [chapter, verse] pairs (capped). Empty when
  // the first verse does not exist in the Hebrew text.
  function span(s, chapters) {
    var out = [], c = s.c1, v = s.v1;
    var first = chapters[String(c)];
    if (!first || v > first.length) return out;
    while (out.length < MAX_VERSES) {
      out.push([c, v]);
      if (c === s.c2 && v >= s.v2) break;
      var len = chapters[String(c)].length;
      if (v < len) v++;
      else if (chapters[String(c + 1)] && c < s.c2) { c++; v = 1; }
      else break;
    }
    return out;
  }

  function render(s, refEl) {
    build();
    state = s;
    titleEl.textContent = label(s);
    prevBtn.disabled = nextBtn.disabled = true;
    function show(html, cls) { textEl.innerHTML = html; textEl.className = 'bp-text' + (cls ? ' ' + cls : ''); }
    var known = BOOKS.indexOf(s.book) >= 0;
    pane.classList.add('bp-open');
    if (!known) { show('<div class="bp-msg">' + escapeHtml(T.noBook) + '</div>'); pad(); reveal(refEl); return; }
    show('<div class="bp-msg">' + escapeHtml(T.loading) + '</div>');
    load(s.book, function (ok) {
      if (state !== s) return;                      // another reference was clicked meanwhile
      if (!ok) { show('<div class="bp-msg">' + escapeHtml(T.failed) + '</div>'); pad(); return; }
      var chapters = store[s.book], verses = span(s, chapters);
      if (!verses.length) { show('<div class="bp-msg">' + escapeHtml(T.noVerse) + '</div>'); pad(); reveal(refEl); return; }
      var target = s.target, nums = entryNumbers();
      show(verses.map(function (cv) {
        var n = (cv[0] !== s.c1 ? cv[0] + ':' : '') + cv[1], vs = chapters[String(cv[0])][cv[1] - 1];
        return '<span class="bp-v"><span class="bp-n">' + n + '</span>' + verseHtml(vs[0], vs[1], target, nums) + '</span>';
      }).join(''));
      prevBtn.disabled = !neighbour(s, -1, chapters); nextBtn.disabled = !neighbour(s, 1, chapters);
      pad(); reveal(refEl);
    });
  }

  // The verse before or after the first or last verse shown (crossing chapters).
  function neighbour(s, dir, chapters) {
    var c = dir < 0 ? s.c1 : s.c2, v = dir < 0 ? s.v1 : s.v2;
    if (dir < 0) { if (v > 1) return [c, v - 1]; c--; var p = chapters[String(c)]; return p ? [c, p.length] : null; }
    var cur = chapters[String(c)]; if (cur && v < cur.length) return [c, v + 1];
    return chapters[String(c + 1)] ? [c + 1, 1] : null;
  }

  function step(dir) {
    if (!state) return;
    var chapters = store[state.book], n = chapters && neighbour(state, dir, chapters);
    if (!n) return;
    render({ book: state.book, c1: n[0], v1: n[1], c2: n[0], v2: n[1], target: state.target }, null);
  }

  // Keep the clicked reference visible above the pane.
  function reveal(refEl) {
    if (!refEl || !pane) return;
    var top = window.innerHeight - pane.offsetHeight - 24, r = refEl.getBoundingClientRect();
    if (r.bottom > top) window.scrollBy(0, r.bottom - top + 60);
  }

  function open(refEl) {
    var m = /^(\S+)\s/.exec(refEl.getAttribute('ref') || '');
    var c1 = parseInt(refEl.getAttribute('cBegin'), 10), v1 = parseInt(refEl.getAttribute('vBegin'), 10);
    var c2 = parseInt(refEl.getAttribute('cEnd'), 10), v2 = parseInt(refEl.getAttribute('vEnd'), 10);
    if (!m || !c1 || !v1) return;
    if (!c2) c2 = c1; if (!v2) v2 = v1;
    // Page height changes while the pane opens; measure after padding is applied.
    render({ book: m[1], c1: c1, v1: v1, c2: c2, v2: v2, target: targetWord(refEl) }, refEl);
  }

  // ---- Wiring -----------------------------------------------------------
  function closestRef(node) {
    while (node && node !== document) {
      if (node.nodeType === 1 && node.tagName === 'REF') return node;
      node = node.parentNode;
    }
    return null;
  }

  document.addEventListener('click', function (e) {
    var r = closestRef(e.target);
    if (r) { e.preventDefault(); open(r); }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && state) { close(); return; }
    if ((e.key === 'Enter' || e.key === ' ') && e.target && e.target.tagName === 'REF') {
      e.preventDefault(); open(e.target);
    }
  });

  function init() {
    var st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
    Array.prototype.forEach.call(document.querySelectorAll('ref'), function (r) {
      r.setAttribute('tabindex', '0'); r.setAttribute('role', 'button');
    });
    var from = null, hash = /^#v=([1-3A-Za-z]+)\.(\d+)\.(\d+)(?:-(?:(\d+)\.)?(\d+))?$/.exec(location.hash);
    if (hash) {
      var c2 = hash[4] ? parseInt(hash[4], 10) : parseInt(hash[2], 10);
      from = { book: hash[1], c1: parseInt(hash[2], 10), v1: parseInt(hash[3], 10),
               c2: c2, v2: hash[5] ? parseInt(hash[5], 10) : parseInt(hash[3], 10), target: '' };
    }
    if (from) render(from, null);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
