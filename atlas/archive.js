const el = id => document.getElementById(id);
const base = 'https://github.com/kits-software/atlantis/blob/main/';
const normalize = s => s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
let files = [], type = 'All', limit = 40;

function render() {
  const q = normalize(el('query').value.trim());
  const rows = files.filter(([path,title,category]) =>
    (type === 'All' || type === category) && normalize(path+' '+title).includes(q));
  el('count').textContent = rows.length + (rows.length === 1 ? ' file' : ' files');
  el('results').replaceChildren(...rows.slice(0,limit).map(([path,title,category]) => {
    const a = document.createElement('a');
    const format = path.split('.').pop();
    a.className = 'row';
    a.href = (category === 'Imagery' || format === 'kml' ? '' : base) + path;
    a.title = path;
    const label = document.createElement('span');
    label.textContent = format.toUpperCase() + (format === 'kml' ? ' ↓' : ' ↗');
    a.append(title, label);
    return a;
  }));
  el('more').hidden = limit >= rows.length;
  for (const b of el('filters').children) b.setAttribute('aria-pressed', b.textContent === type);
}

try {
  const response = await fetch('atlas/files.json');
  if (!response.ok) throw Error(response.status);
  files = await response.json();
  if (!files.every(([p,t,c]) => /^[\w./-]+$/.test(p) && !p.includes('..') && t && c)) throw Error('Index');
  for(const name of ['All','Reports','Imagery','Maps','Data','Code']) {
    const button = document.createElement('button');
    button.textContent = name;
    button.onclick = () => { type = name; limit = 40; render(); };
    el('filters').append(button);
  }
  el('query').oninput = () => { limit = 40; render(); };
  el('more').onclick = () => { limit += 100; render(); };
  render();
} catch {
  el('count').textContent = 'Index unavailable. Browse on GitHub.';
}
