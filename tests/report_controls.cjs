// Exercise the report controller as a unit. The doubles record view operations.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

class Element {
  constructor() {
    this.children = [];
    this.style = {};
    this.attributes = {};
    this.textContent = "";
    this.hidden = false;
  }
  append(...items) { this.children.push(...items); }
  replaceChildren(...items) { this.children = items; }
  setAttribute(key, value) { this.attributes[key] = value; }
  click() { this.onclick?.(); }
}

function controller(report) {
  const html = fs.readFileSync(report, "utf8");
  const names = [...html.matchAll(/\sid="([^"]+)"/g)].map(match => match[1]);
  const elements = Object.fromEntries(names.map(name => [name, new Element()]));
  let saved;
  const context = {
    document: {
      getElementById: name => { assert.ok(elements[name], name); return elements[name]; },
      createElement: () => new Element(),
      createElementNS: () => new Element(),
    },
    Blob,
    URL: { createObjectURL: blob => { saved = blob; return "blob:unit-test"; }, revokeObjectURL() {} },
    setTimeout: callback => callback(),
  };
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  vm.runInNewContext(script, context);
  return { elements, saved: () => saved };
}

async function main() {
  const {elements: view, saved} = controller("results/report.html");
  assert.equal(view.focusid.textContent, "STREAM 1  /  REQUEST 3  /  SAMPLE 2");
  assert.equal(view.focusrpc.textContent, "0.419 ms");
  assert.equal(view.focusage.textContent, "15.281 ms");
  assert.match(view.cause.textContent, /line 13/);
  assert.equal(view.track.children.length, 6);
  assert.equal(view.hidden.textContent, 50);
  assert.equal(view.ledger.children.length, 8);
  view.next.click();
  assert.match(view.range.textContent, /9–16 of 80/);
  view.prev.click();
  view.filter.value = "Hidden misses";
  view.filter.onchange();
  assert.match(view.range.textContent, /of 50/);
  const second = view.ledger.children[1].children[0].children[0];
  second.click();
  assert.equal(view.detailtitle.textContent, "Stream 1 / request 3");
  assert.match(view.evidence.textContent, /line 8/);
  assert.equal(view.phases.children.length, 4);
  view.filter.value = "Unknown";
  view.filter.onchange();
  assert.equal(view.inspector.hidden, true);
  assert.equal(view.empty.hidden, false);
  view.download.click();
  const exported = JSON.parse(await saved().text());
  assert.equal(exported.rows.length, 80);
  const {elements: kernel} = controller("results/qnx-fixture.html");
  assert.match(kernel.evidence.textContent, /THREPLY/);
  assert.match(kernel.evidence.textContent, /PID 4113/);
  const {elements: loss} = controller("build/loss-test.html");
  loss.filter.value = "Unknown";
  loss.filter.onchange();
  assert.match(loss.explain.textContent, /Missing use/);
  assert.equal(loss.bar.hidden, true);
  assert.equal(loss.warning.hidden, false);
  console.log("Report controller checks passed: selection, pagination, filters, empty state, phase detail, kernel evidence, loss and JSON export.");
}
main().catch(error => { console.error(error); process.exitCode = 1; });
