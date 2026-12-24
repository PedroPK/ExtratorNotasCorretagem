const { readFileSync } = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const test = require('node:test');
const assert = require('node:assert/strict');

const html = readFileSync(path.join(__dirname, '..', 'assets', 'notes.html'), 'utf8');
const start = html.indexOf('    function notesBuildTsv(rows) {');
const end = html.indexOf('    async function notesCopyRows(', start);
assert.ok(start !== -1 && end !== -1, 'notesBuildTsv must be present in the page');
const context = { notesColumns: ['Ticker', 'Preço'] };
vm.runInNewContext(html.slice(start, end), context);

test('builds tab-separated rows with escaped special characters', () => {
  const rows = [
    { Ticker: 'PETR4', Preço: '12,34' },
    { Ticker: 'VALE3', Preço: 'com\t"aspas"\ne quebra' },
  ];
  assert.equal(
    context.notesBuildTsv(rows),
    'Ticker\tPreço\nPETR4\t12,34\nVALE3\t"com\t""aspas""\ne quebra"',
  );
  assert.equal(context.notesBuildTsv([]), '');
});
