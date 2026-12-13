// Shared by every guide page. Everything here is built from the page's headings and
// pictures, so the author's text in the HTML never needs to be repeated.
const $ = selector => document.querySelector(selector);
const make = (tag, props = {}, ...children) => {
  const el = Object.assign(document.createElement(tag), props);
  el.append(...children);
  return el;
};
const store = {
  get(key) { try { return JSON.parse(localStorage.getItem(key)); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch {} },
};
const pageKey = url => url.split(/[?#]/)[0].split('/').pop().replace(/\.html$/, '') || 'index';
const here = pageKey(location.pathname);
const stageOf = url => {
  const [page, id] = url.split('#');
  if (pageKey(page) === 'index') return id === 'reset' ? 'reset' : id ? 'early' : 'home';
  return { 'difficulty-climbing': 'climbing', torment: 'torment', boosted: 'boosted',
           'super-boosted': 'super' }[pageKey(page)] || 'guide';
};
const chevron = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 5 7 7-7 7"/></svg>';

/* messages */
const toast = make('div', { id: 'toast', hidden: true });
toast.setAttribute('role', 'status');
document.body.append(toast);
let toastTimer;
function say(message) {
  toast.textContent = message;
  toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.hidden = true; }, 1800);
}
const copy = (text, message) =>
  navigator.clipboard?.writeText(text).then(() => say(message), () => {});

/* headings: each gets a link */
const headings = [...document.querySelectorAll('main :is(h2,h3,h4,h5,h6)[id]')];
const titles = new Map(headings.map(h => [h, h.textContent]));
headings.forEach(h => {
  const anchor = make('a', { className: 'anchor', href: '#' + h.id, textContent: '#' });
  anchor.setAttribute('aria-label', 'Copy link to ' + titles.get(h));
  anchor.onclick = () => copy(location.href.split(/[?#]/)[0] + '#' + h.id, 'Link copied');
  h.append(anchor);
});

/* contents outline */
const contents = $('#contents');
const menu = $('#menu');
const outline = make('ul');
(window.GUIDE_PAGES || []).forEach(page => {
  const open = pageKey(page.u) === here;
  const item = make('li');
  item.dataset.stage = stageOf(page.u);
  const link = make('a', { href: page.u, textContent: page.t });
  const list = make('ul', { className: 'sections', hidden: !open });
  page.s.forEach(([id, title, level]) => {
    if (title === page.t) return;
    const entry = make('li', { className: 'l' + level },
      make('a', { href: (open ? '' : page.u) + '#' + id, textContent: title }));
    if (stageOf(page.u + '#' + id) !== 'guide') entry.dataset.stage = stageOf(page.u + '#' + id);
    list.append(entry);
  });
  const toggle = make('button', { type: 'button', innerHTML: chevron });
  toggle.setAttribute('aria-label', 'Sections of ' + page.t);
  toggle.setAttribute('aria-expanded', open);
  toggle.onclick = () => {
    list.hidden = !list.hidden;
    toggle.setAttribute('aria-expanded', !list.hidden);
  };
  const row = make('div', { className: 'row' }, link);
  if (list.children.length) row.append(toggle);
  item.append(row, list);
  outline.append(item);
});
contents.append(outline);

const wide = matchMedia('(min-width:1040px)');
function setMenu(open) {
  contents.classList.toggle('open', open && !wide.matches);
  menu.setAttribute('aria-expanded', contents.classList.contains('open'));
  $('main').inert = contents.classList.contains('open');
  if (open) {
    const at = contents.querySelector('[aria-current]');
    if (at) contents.scrollTop = at.offsetTop - contents.clientHeight / 3;
  }
}
menu.onclick = () => setMenu(!contents.classList.contains('open'));
$('#where').onclick = () => wide.matches ? scrollTo({ top: 0 }) : menu.onclick();
contents.addEventListener('click', e => { if (e.target.closest('a')) setMenu(false); });
document.addEventListener('click', e => {
  if (contents.classList.contains('open') && !e.target.closest('#contents, .bar')) setMenu(false);
});
wide.addEventListener('change', () => setMenu(false));

/* where the reader is */
const where = $('#where');
const pageName = where.textContent;
const progress = $('#progress');
const toTop = make('button', { id: 'totop', type: 'button', hidden: true,
  innerHTML: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 14 7-7 7 7"/></svg>' });
toTop.setAttribute('aria-label', 'Back to top');
toTop.onclick = () => scrollTo({ top: 0 });
document.body.append(toTop);

let current;
let saveTimer;
let lastY = 0;
function track() {
  const room = document.documentElement.scrollHeight - innerHeight;
  progress.style.transform = `scaleX(${room > 0 ? Math.min(1, scrollY / room) : 0})`;
  if (Math.abs(scrollY - lastY) > 6) {
    toTop.hidden = scrollY < 1200 || scrollY > lastY;
    lastY = scrollY;
  }

  const line = $('.bar').offsetHeight + 60;
  let at;
  for (const h of headings) {
    if (h.getBoundingClientRect().top > line) break;
    at = h;
  }
  if (room > 0 && scrollY >= room - 2) at = headings.at(-1);
  if (at === current) return;
  current = at;
  where.textContent = at ? titles.get(at) : pageName;
  contents.querySelector('[aria-current]')?.removeAttribute('aria-current');
  const link = at ? contents.querySelector(`a[href="#${at.id}"]`)
                  : contents.querySelector('.sections:not([hidden])')?.previousElementSibling.querySelector('a');
  if (link) {
    link.setAttribute('aria-current', 'location');
    // Keep the sidebar following along without moving the page itself.
    if (wide.matches) {
      const top = link.offsetTop - contents.offsetTop;
      if (top < contents.scrollTop + 40 || top > contents.scrollTop + contents.clientHeight - 80) {
        contents.scrollTop = top - contents.clientHeight / 3;
      }
    }
  }
}
addEventListener('scroll', () => {
  track();
  // Remember the place, for "Continue reading" on the home page.
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => {
    if (current && scrollY > 600) {
      store.set('eht-place', { u: (here === 'index' ? 'index' : here) + '.html#' + current.id, t: titles.get(current) });
    }
  }, 600);
}, { passive: true });
track();

const resume = $('#resume');
const place = store.get('eht-place');
if (resume && place && /^[a-z-]+\.html#[a-z0-9-]+$/.test(place.u)) {
  resume.href = place.u.replace(/^index\.html/, '');
  resume.textContent = 'Continue: ' + place.t;
  resume.hidden = false;
}

/* light and dark: dark unless the reader picks light */
const root = document.documentElement;
const tint = () => $('meta[name="theme-color"]').content = root.dataset.theme === 'light' ? '#ffffff' : '#1a1816';
tint();
$('#theme').onclick = () => {
  root.dataset.theme = root.dataset.theme === 'light' ? 'dark' : 'light';
  try { localStorage.setItem('eht-theme', root.dataset.theme); } catch {}
  tint();
};

/* search */
// Curly and straight apostrophes count as the same letter.
const plain = text => text.toLowerCase().replace(/[’‘]/g, "'");
const wordsOf = text => plain(text).split(/\s+/).filter(Boolean);
// A word matches from its start: "rune" finds "runes", but "ring" skips "entering".
function seek(text, word, from = 0) {
  let i = text.indexOf(word, from);
  while (i > 0 && /[a-z0-9]/.test(text[i - 1]) && /^[a-z0-9]/.test(word)) i = text.indexOf(word, i + 1);
  return i;
}
const matches = (text, words) => { const low = plain(text); return words.every(w => seek(low, w) >= 0); };

// Text split into alternating plain and matched pieces, as DOM nodes.
function marked(text, words) {
  const found = plain(text);
  const parts = [];
  let done = 0;
  while (done < text.length) {
    let next = text.length, length = 0;
    words.forEach(w => {
      const i = seek(found, w, done);
      if (i >= 0 && i < next) { next = i; length = w.length; }
    });
    if (next > done) parts.push(text.slice(done, next));
    if (length) parts.push(make('mark', { textContent: text.slice(next, next + length) }));
    done = next + length;
  }
  return parts;
}

function snippet(text, words) {
  const low = plain(text);
  const first = Math.min(...words.map(w => seek(low, w)).filter(i => i >= 0), Infinity);
  const at = first === Infinity ? 0 : Math.max(0, first - 40);
  const from = at ? low.indexOf(' ', at) + 1 : 0;
  return make('span', {}, from ? '…' : '', ...marked(text.slice(from, from + 120), words),
    from + 120 < text.length ? '…' : '');
}

const input = make('input', { type: 'search', placeholder: 'Search the guide (runes, gems…)', autocomplete: 'off' });
input.setAttribute('aria-label', 'Search the guide');
const close = make('button', { type: 'button', textContent: 'Close' });
const out = make('div', { className: 'out' });
const dialog = make('dialog', { id: 'search' }, make('div', { className: 'top' }, input, close), out);
dialog.setAttribute('aria-label', 'Search');
document.body.append(dialog);

let asked = false;
function loadIndex() {
  if (asked) return;
  asked = true;
  const script = make('script', { src: 'search-index.js' });
  script.onload = search;
  script.onerror = () => {
    asked = false;
    script.remove();
    out.replaceChildren(make('p', { className: 'note', textContent: 'Search didn’t load. Close this and try again.' }));
  };
  document.head.append(script);
}

function search() {
  const words = wordsOf(input.value);
  if (!words.length || !window.GUIDE_INDEX) {
    out.replaceChildren(make('p', { className: 'note', textContent: words.length ? 'Loading…' : 'Type a word, like runes or gems.' }));
    return;
  }
  const found = window.GUIDE_INDEX.filter(r => matches(r.h + ' ' + r.t, words));
  // Best first: named after the search, then containing the exact phrase, then reading order.
  const phrase = words.join(' ');
  const score = r => (matches(r.h, words) ? 2 : 0) + (plain(r.t).includes(phrase) ? 1 : 0);
  found.sort((a, b) => score(b) - score(a));
  const count = make('p', { className: 'note', textContent: found.length
    ? `${found.length} ${found.length === 1 ? 'section' : 'sections'}`
    : `Nothing matches “${input.value.trim()}”. Try a shorter word.` });
  count.setAttribute('role', 'status');
  const list = make('ul');
  found.forEach(r => {
    const link = make('a', { href: r.u }, make('b', {}, ...marked(r.h, words)),
      ...(r.h === r.p ? [] : [make('small', { textContent: r.p })]), snippet(r.t, words));
    link.onclick = e => {
      if (e.metaKey || e.ctrlKey) return;
      e.preventDefault();
      go(r.u, input.value.trim());
    };
    const item = make('li', {}, link);
    item.dataset.stage = stageOf(r.u);
    list.append(item);
  });
  out.replaceChildren(count, list);
  out.scrollTop = 0;
}

function openSearch() {
  setMenu(false);
  loadIndex();
  dialog.showModal();
  input.select();
  search();
}
$('#find').onclick = openSearch;
close.onclick = () => dialog.close();
dialog.onclick = e => { if (e.target === dialog) dialog.close(); };
input.oninput = search;
dialog.addEventListener('keydown', e => {
  const links = [...out.querySelectorAll('a')];
  const i = links.indexOf(document.activeElement);
  if (e.key === 'ArrowDown' && links.length) { e.preventDefault(); links[Math.min(i + 1, links.length - 1)].focus(); }
  if (e.key === 'ArrowUp' && links.length) { e.preventDefault(); i > 0 ? links[i - 1].focus() : input.focus(); }
  if (e.key === 'Enter' && document.activeElement === input) links[0]?.click();
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') setMenu(false);
  const typing = /^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName);
  if ((e.key === '/' && !typing) || (e.key === 'k' && (e.metaKey || e.ctrlKey))) {
    e.preventDefault();
    if (!dialog.open) openSearch();
  }
});

// Mark the searched words in the section a result points to.
function highlight(id, query) {
  document.querySelectorAll('mark.hit').forEach(m => {
    const parent = m.parentNode;
    m.replaceWith(...m.childNodes);
    parent.normalize();
  });
  const words = wordsOf(query);
  if (!words.length) return;
  const heading = id && document.getElementById(id);
  let scope = [$('main section.card')];
  if (heading) {
    const card = heading.closest('section.card');
    scope = [card || heading];
    if (!card && heading.nextElementSibling?.matches('section.card')) scope.push(heading.nextElementSibling);
  }
  scope.filter(Boolean).forEach(el => {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(node => {
      const parts = marked(node.data, words);
      if (!parts.some(p => typeof p !== 'string')) return;
      parts.forEach(p => { if (typeof p !== 'string') p.className = 'hit'; });
      node.replaceWith(...parts);
    });
  });
}

function go(url, query) {
  const [page, id] = url.split('#');
  if (pageKey(page) !== here) {
    location.href = `${page}?find=${encodeURIComponent(query)}${id ? '#' + id : ''}`;
    return;
  }
  dialog.close();
  highlight(id, query);
  if (id) { location.hash = id; document.getElementById(id)?.scrollIntoView(); }
  else scrollTo({ top: 0 });
}

const wanted = new URLSearchParams(location.search).get('find');
if (wanted) {
  const id = location.hash.slice(1);
  highlight(id, wanted);
  history.replaceState(null, '', location.pathname + location.hash);
  document.fonts.ready.then(() => document.getElementById(id)?.scrollIntoView({ behavior: 'instant' }));
}

/* coupon codes copy with a tap */
document.querySelectorAll('main section.card b').forEach(b => {
  const code = b.textContent.trim();
  if (!/^[A-Z]{8,}$/.test(code)) return;
  const button = make('button', { type: 'button', className: 'code', textContent: code });
  button.setAttribute('aria-label', 'Copy code ' + code);
  button.onclick = () => copy(code, 'Code copied');
  b.replaceWith(button, b.textContent.endsWith(' ') ? ' ' : '');
});

/* links that leave the guide open in a new tab */
document.querySelectorAll('main a[href^="http"]').forEach(a => {
  a.target = '_blank';
  a.rel = 'noopener';
});

/* tap a screenshot to enlarge it; tap it again for full size */
const zoom = make('dialog', { id: 'zoom' });
zoom.innerHTML = '<div class="view"><img alt=""></div><p></p><form method="dialog"><button>Close</button></form>';
document.body.append(zoom);
const view = zoom.querySelector('.view');
const big = zoom.querySelector('img');
view.onclick = e => {
  if (e.target === big) big.classList.toggle('full');
  else zoom.close();
};
document.querySelectorAll('.card figure img').forEach(img => {
  const button = make('button', { type: 'button', className: 'shot' });
  button.setAttribute('aria-label', 'Enlarge screenshot: ' + img.alt);
  img.replaceWith(button);
  button.append(img);
  button.onclick = () => {
    big.src = img.src;
    big.alt = img.alt;
    big.classList.remove('full');
    zoom.querySelector('p').textContent = img.alt;
    zoom.showModal();
  };
});
