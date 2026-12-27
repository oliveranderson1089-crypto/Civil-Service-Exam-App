'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const { boot } = require('./harness');

test('备用素材可单篇生成和补齐，缺料日跳过，历史文章可打开', async t => {
  const days = [
    { date: '2026-12-27', fallback: '当日时政 + 2026-12-09 素材复习', n: 9, nl: 3 },
    { date: '2026-12-26', nosucai: 1, n: 0 },
    { date: '2026-12-01', eid: 7, title: '已生成', words: 960 },
  ];
  const h = boot({ fetch: () => ({ json: { days } }) });
  t.after(() => h.close());
  await h.run('loadWrDays()');
  const doc = h.window.document;
  const btn = doc.querySelector('#wr-backfill');
  assert.equal(btn.disabled, false);
  assert.match(btn.textContent, /还差 1 天/);
  assert.match(doc.querySelector('#wr-days').textContent, /当日时政/);
  assert.ok(doc.querySelector('[data-wgen="2026-12-27"]'));
  assert.ok(!doc.querySelector('[data-wgen="2026-12-26"]'));
  assert.ok(doc.querySelector('[data-weid="7"]'));
});

test('已有备用文章也要提示原素材断更，更新后提示消失', async t => {
  const json = { missing_material: '2026-12-27', days: [
    { date: '2026-12-27', eid: 7, title: '已生成', words: 960 },
  ] };
  const h = boot({ fetch: () => ({ json }) });
  t.after(() => h.close());
  const intro = h.window.document.querySelector('#wr-daily-intro');
  await h.run('loadWrDays()');
  assert.match(intro.textContent, /2026-12-27 的写作素材尚未更新/);
  json.missing_material = null;
  await h.run('loadWrDays()');
  assert.doesNotMatch(intro.textContent, /尚未更新/);
});
