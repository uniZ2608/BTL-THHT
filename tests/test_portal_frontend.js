// Run with Node.js: tests browser state transitions using a minimal DOM and mocked fetch.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const nodes = new Map();
function node(id) {
  if (!nodes.has(id)) {
    const hidden = new Set();
    nodes.set(id, {
      value: '', textContent: '', children: [],
      classList: {toggle(name, enabled) { if (enabled) hidden.add(name); else hidden.delete(name); }, contains(name) { return hidden.has(name); }},
      addEventListener(name, handler) { this[name] = handler; },
      appendChild(child) { this.children.push(child); },
      replaceChildren() { this.children = []; }
    });
  }
  return nodes.get(id);
}
const requests = [];
const context = {document: {getElementById: node, createElement: () => node(Symbol())},
  fetch: (url) => new Promise(resolve => requests.push({url, resolve})), AbortController, Intl};
vm.runInNewContext(fs.readFileSync('frontend/app.js', 'utf8'), context);
const form = node('search-form');
const input = node('student-id-input');
const event = {preventDefault() {}};
const student = id => ({student_id:id, full_name:id, class_name:'A', major:'A', faculty:'A', academic_year:'2024', email:'test', status:'Đang học'});
const result = id => ({student:student(id), finance:null, finance_status:'unavailable', finance_message:'Finance lỗi'});
const response = data => ({ok:true, json:async () => data});

(async () => {
  input.value = 'B24DCCC001';
  const oldRequest = form.submit(event);
  input.value = 'B24DCCC002';
  const newRequest = form.submit(event);
  requests[1].resolve(response(result('B24DCCC002')));
  await newRequest;
  requests[0].resolve(response(result('B24DCCC001')));
  await oldRequest;
  assert.equal(node('st-id').textContent, 'B24DCCC002');
  assert.equal(node('finance-content').classList.contains('hidden'), true);
  assert.equal(node('finance-warning').classList.contains('hidden'), false);
  input.value = 'B24@001';
  await form.submit(event);
  assert.equal(requests.length, 2);
  assert.equal(node('error-box').classList.contains('hidden'), false);
  console.log('PASS: phản hồi cũ không ghi đè; Finance lỗi ẩn số tiền; mã sai không gửi request');
})().catch(err => { console.error(err); process.exitCode = 1; });
