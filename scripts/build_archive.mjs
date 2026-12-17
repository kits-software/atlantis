import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { extname, basename } from 'node:path';
import { strict as assert } from 'node:assert';

const pinned = [
  'research/expedition-journal.md',
  'research/atlantis-aoi-report.md',
  'research/reader-agreement/README.md',
  'research/blind-coasts/README.md',
  'research/blanca-imagery/README.md',
  'research/phase2/current-finding.md',
  'research/phase2/candidate-frontier.md',
  'research/phase2/README.md',
  'research/method.md',
  'research/source-register.md',
];
const types = {
  md:'Reports', png:'Imagery', jpg:'Imagery', svg:'Imagery', kml:'Maps', geojson:'Maps',
  json:'Data', csv:'Data', txt:'Data', sha256:'Data', py:'Code', mjs:'Code', html:'Code',
};
const paths = execFileSync('git', ['-c','core.fsmonitor=false','ls-files','-z','--',
  'research', 'plates', 'spatial', 'sources/open-data-manifest.json', 'scripts', 'CREDITS.md'],
  { encoding:'utf8' }).split('\0').filter(Boolean);
const records = paths.map(path => {
  const format = extname(path).slice(1);
  assert(types[format] && !path.includes('..') && !path.startsWith('/') && !path.includes('cache/'), path);
  const bytes = readFileSync(path);
  const viewer = format === 'html' && path.startsWith('plates/');
  let title = path.replace(/^[^/]+\//, '').replace(/^phase2\//, '');
  if (format === 'md') {
    const heading = bytes.toString().match(/^#\s+(.+)$/m);
    assert(heading, path);
    title = heading[1].replace(/\*\*/g, '').trim();
  }
  if (viewer) {
    title = { 'compare.html':'Doña Blanca · Compare historical imagery',
      'explorer.html':'Ten coastal windows · Blind viewer',
      'fieldbook.html':'Five coastal windows · Fieldbook' }[basename(path)];
    assert(title, path);
  }
  return [path, title, viewer ? 'Imagery' : types[format], bytes.length];
});
const rank = path => pinned.includes(path) ? pinned.indexOf(path) :
  path.startsWith('plates/') && path.endsWith('.html') ? 10 :
  path.includes('reader-agreement/') ? 11 : 12;
records.sort(([a, x],[b, y])=>rank(a)-rank(b)||x.localeCompare(y,'en'));
assert(pinned.every(p=>paths.includes(p)));
const output = JSON.stringify(records) + '\n';
if(process.argv.includes('--check')) assert(readFileSync('atlas/files.json','utf8')===output, 'Stale archive');
else writeFileSync('atlas/files.json',output);
console.log(records.length, 'indexed files');
