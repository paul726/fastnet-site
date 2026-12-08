// The questions a page shows and the questions its structured data lists are
// the same ones: a question added to the page without its entry (or the other
// way round) fails here. Run: node tests/faq-schema.test.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const decode = (s) => s.replace(/<[^>]+>/g, '')
  .replace(/&mdash;/g, '—').replace(/&ndash;/g, '–').replace(/&rsquo;/g, '’').replace(/&lsquo;/g, '‘')
  .replace(/&ldquo;/g, '“').replace(/&rdquo;/g, '”').replace(/&amp;/g, '&').replace(/&quot;/g, '"')
  .replace(/&#39;/g, "'").replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim();

for (const [file, count] of [['index.html', 17], ['windows.html', 8], ['mac.html', 9]]) {
  const html = readFileSync(new URL(`../${file}`, import.meta.url), 'utf8');
  const shown = [...html.matchAll(/<details><summary>(.*?)<\/summary>/gs)].map((m) => decode(m[1]));
  const blocks = [...html.matchAll(/<script type="application\/ld\+json">\n(.*?)\n<\/script>/gs)].map((m) => JSON.parse(m[1]));
  const faq = blocks.flatMap((b) => b['@graph'] || [b]).find((n) => n['@type'] === 'FAQPage');
  assert.ok(faq, `${file}: no FAQPage in the structured data`);
  const listed = faq.mainEntity.map((q) => q.name);
  assert.equal(shown.length, count, `${file}: expected ${count} questions on the page, found ${shown.length} (update this number with the page)`);
  assert.deepEqual(listed, shown, `${file}: the structured data and the page list different questions`);
  for (const q of faq.mainEntity) assert.ok(q.acceptedAnswer.text.length > 20, `${file}: empty answer for "${q.name}"`);
}
const pd = readFileSync(new URL('../proxydeck.html', import.meta.url), 'utf8');
assert.ok(/"@type": "SoftwareApplication"/.test(pd) && /apps\.apple\.com\/app\/id6777330755/.test(pd), 'proxydeck.html names the iPhone app and its App Store page');
console.log('faq-schema: all passed');
