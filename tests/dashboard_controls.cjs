// Exercise the shipped script with an in-memory adapter for its DOM controls.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const html = fs.readFileSync('dashboard/index.html', 'utf8');
const elements = new Map();
const groups = new Map();
const document = {
  getElementById(id) {
    if (!elements.has(id)) elements.set(id, {});
    return elements.get(id);
  },
  querySelectorAll(selector) {
    const key = selector.slice(6, -1);
    const markup = this.getElementById('content').innerHTML;
    const buttons = [...markup.matchAll(new RegExp('data-' + key + '="([^"]+)"', 'g'))]
      .map(match => ({ dataset: { [key]: match[1] } }));
    groups.set(key, buttons);
    return buttons;
  }
};
vm.runInNewContext(html.match(/<script>([\s\S]+?)<\/script>/)[1], {document});
const control = id => elements.get(id);
const change = (id, value) => control(id).onchange({target: {value}});
const content = () => control('content').innerHTML;
for (const [scenario, first] of Object.entries({uniform:300, burst:310, source_spike:320, local:330})) {
  change('scenario', scenario);
  for (let seed = first; seed < first + 4; seed++) {
    change('seed', seed);
    for (let mode = 0; mode < 2; mode++) {
      for (let t=10; t<=200; t+=10) {
        change('time', t);
        assert.equal(groups.get('router').length, 16);
        assert.doesNotMatch(content(), /NaN|undefined|Infinity/);
      }
      for (const button of groups.get('router')) {
        button.onclick();
        assert.ok(content().includes('Routeur ' + button.dataset.router));
      }
      control('toggle').onclick();
    }
    control('detect').onclick();
    for (const button of groups.get('m')) {
      button.onclick();
      assert.doesNotMatch(content(), /NaN|undefined|Infinity/);
    }
    control('super').onclick();
  }
}
console.log('Dashboard interaction checks passed');
