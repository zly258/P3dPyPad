const cards = Array.from(document.querySelectorAll('.card'));
const tabs = Array.from(document.querySelectorAll('.tab'));
const search = document.getElementById('q');
let cat = 'ALL';

function apply() {
  const kw = (search.value || '').trim().toLowerCase();
  let shown = 0;
  cards.forEach(c => {
    const okCat = cat === 'ALL' || c.dataset.cat === cat;
    const okKw = !kw || c.dataset.text.includes(kw);
    const vis = okCat && okKw;
    c.style.display = vis ? '' : 'none';
    if (vis) shown++;
  });
  document.getElementById('shown').textContent = shown;
}

tabs.forEach(t => t.addEventListener('click', () => {
  tabs.forEach(x => x.classList.remove('active'));
  t.classList.add('active');
  cat = t.dataset.cat;
  apply();
}));
search.addEventListener('input', apply);

const lb = document.getElementById('lightbox');
const lbImg = lb.querySelector('img');
const lbCap = lb.querySelector('.cap');
cards.forEach(c => c.addEventListener('click', () => {
  const img = c.querySelector('img');
  if (!img || !img.getAttribute('src')) return;
  lbImg.src = img.src;
  lbCap.textContent = c.dataset.title;
  lb.classList.add('on');
}));
lb.addEventListener('click', () => lb.classList.remove('on'));
document.addEventListener('keydown', e => { if (e.key === 'Escape') lb.classList.remove('on'); });
apply();
