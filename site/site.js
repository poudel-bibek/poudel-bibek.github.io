// The theme button, tiles that lean under the pointer, blocks that rise in while scrolling, links that open in a new tab, and getting the next page ready.

const root = document.documentElement;
const calm = matchMedia('(prefers-reduced-motion: reduce)');

// ---- The header gets a thin line once the page moves under it ----
const header = document.querySelector('.top');
const mark = () => header.classList.toggle('moved', scrollY > 24);
addEventListener('scroll', mark, { passive: true });
mark();

// ---- On phones, once the name has scrolled away, its initials and the theme button join the links ----
const phone = matchMedia('(max-width: 40rem)');
const links = [...header.querySelectorAll('nav a')];
function dock(slide) {
  const docked = phone.matches && header.classList.contains('moved')
    && header.getBoundingClientRect().top <= parseFloat(getComputedStyle(header).top) + 0.5;
  if (docked === header.classList.contains('docked')) return;
  const before = links.map((link) => link.getBoundingClientRect().left);
  header.classList.toggle('docked', docked);
  if (!slide || calm.matches || !phone.matches) return;
  const timing = { duration: 260, easing: 'ease-out' };
  links.forEach((link, i) => {
    const moved = before[i] - link.getBoundingClientRect().left;
    link.animate([{ transform: `translateX(${moved}px)` }, { transform: 'none' }], timing);
  });
  for (const part of header.querySelectorAll('.name, .theme')) part.animate([{ opacity: 0 }, { opacity: 1 }], timing);
}
addEventListener('scroll', () => dock(true), { passive: true });
phone.addEventListener('change', () => dock(false));
dock(false);

// ---- Morning and night ----
// The other scene is loaded first, so the fade never shows a gap.
const other = () => (root.dataset.theme === 'dark' ? 'light' : 'dark');
const scene = document.querySelector('.scene');
const fetched = {};

function fetchScene(theme) {
  if (!scene) return Promise.resolve();
  return fetched[theme] ??= Object.assign(new Image(), {
    src: `/img/mountains/${scene.classList[1]}-${theme}.webp`,
  }).decode().catch(() => {});
}

const themeButton = document.querySelector('.theme');
themeButton.addEventListener('click', async () => {
  const theme = other();
  await Promise.race([fetchScene(theme), new Promise((done) => setTimeout(done, 700))]);
  const change = () => {
    root.dataset.theme = theme;
    localStorage.setItem('pref-theme', theme);
  };
  if (!document.startViewTransition || calm.matches) return change();
  root.classList.add('dawn');
  await document.startViewTransition(change).finished.catch(() => {});
  root.classList.remove('dawn');
});
// A fade between pages that the browser skips (in a background tab, say) is not an error.
for (const name of ['pageswap', 'pagereveal']) {
  addEventListener(name, (event) => event.viewTransition?.ready.catch(() => {}));
}
// A page made ready earlier, or reopened with the back button, takes the theme chosen since.
const catchUp = () => { root.dataset.theme = localStorage.getItem('pref-theme') || 'light'; };
document.addEventListener('prerenderingchange', catchUp);
addEventListener('pageshow', (event) => { if (event.persisted) catchUp(); });
addEventListener('load', () => (window.requestIdleCallback ?? setTimeout)(() => fetchScene(other())));

// ---- Tiles lean a little towards the pointer (style.css says how much) ----
for (const tile of document.querySelectorAll('.tile')) {
  tile.addEventListener('pointermove', (event) => {
    const box = tile.getBoundingClientRect();
    tile.style.setProperty('--x', ((event.clientX - box.left) / box.width * 2 - 1).toFixed(2));
    tile.style.setProperty('--y', ((event.clientY - box.top) / box.height * 2 - 1).toFixed(2));
  });
}

// ---- Blocks below the screen rise in once, as you reach them ----
// Anything already on screen is left alone, so nothing ever waits to be read.
if (!calm.matches && 'IntersectionObserver' in window) {
  const seen = new IntersectionObserver((blocks) => {
    for (const block of blocks) {
      if (!block.isIntersecting) continue;
      block.target.classList.remove('below');
      seen.unobserve(block.target);
    }
  }, { rootMargin: '1000000px 0px -7% 0px' });      // counts everything above too, so a jump down skips nothing
  for (const block of document.querySelectorAll('.entry, .post, .rows, .bio > :not(.hello)')) {
    if (block.getBoundingClientRect().top < innerHeight) continue;
    block.classList.add('arrives', 'below');
    seen.observe(block);
  }
}

// ---- Other sites and PDFs open in a new tab ----
for (const link of document.links) {
  if (link.protocol !== 'mailto:' && (link.host !== location.host || link.pathname.startsWith('/pdfs/'))) {
    link.target = '_blank';
  }
}

// ---- The next page is made ready as soon as the pointer rests on its link ----
if (HTMLScriptElement.supports?.('speculationrules')) {
  const rules = document.createElement('script');
  rules.type = 'speculationrules';
  const pages = { and: [{ href_matches: '/*' }, { not: { href_matches: '/pdfs/*' } }, { not: { selector_matches: '[target]' } }] };
  rules.textContent = JSON.stringify({ prerender: [{ where: pages, eagerness: 'moderate' }] });
  document.head.append(rules);
}
