/* The same deterministic comparisons run in the browser and in the build. */
(function (root) {
  'use strict';

  function evaluate(flags, values) {
    return flags.reduce(function (fired, flag, index) {
      var pair = values[index];
      if (!flag.op || !Array.isArray(pair) || !Number.isFinite(pair[0]) || pair[0] < 0) return fired;
      var match = false;
      if (flag.op === 'missing') {
        match = typeof pair[1] === 'boolean' && pair[0] > 0 && !pair[1];
      } else if (Number.isFinite(pair[1]) && pair[1] >= 0) {
        if (flag.op === 'spouse') match = pair[0] > Math.max(0, flag.base - pair[1]);
        if (flag.op === 'gt') match = pair[0] > pair[1];
        if (flag.op === 'neq') match = pair[0] !== pair[1];
      }
      if (match) fired.push(flag.id);
      return fired;
    }, []);
  }

  if (typeof module !== 'undefined' && module.exports) module.exports = evaluate;
  if (!root.document) return;
  var document = root.document;
  var dataNode = document.getElementById('t1-data');
  var review = document.getElementById('t1-review');
  if (!dataNode || !review) return;
  var data = JSON.parse(dataNode.textContent);
  var flags = data.flags.filter(function (flag) { return !!flag.op; });
  var cases = data.cases;
  var selected = 0;
  var controls = Array.from(review.querySelectorAll('[data-case-index]'));
  var description = document.getElementById('t1-case-description');
  var status = document.getElementById('t1-status');
  var clear = document.getElementById('t1-clear');
  var editors = Array.from(review.querySelectorAll('[data-editor-id]'));
  var articles = Array.from(review.querySelectorAll('[data-flag-id]'));
  var reset = document.getElementById('t1-reset');
  var money = new Intl.NumberFormat('en-CA', { style: 'currency', currency: 'CAD', maximumFractionDigits: 0 });

  function fields(editor) {
    return [editor.querySelector('[data-field="0"]'), editor.querySelector('[data-field="1"]')];
  }
  function readValues() {
    return flags.map(function (flag) {
      var editor = editors.find(function (item) { return item.dataset.editorId === String(flag.id); });
      var inputs = fields(editor);
      return inputs.map(function (input) {
        if (input.type === 'checkbox') return input.checked;
        return input.validity.valid && Number.isSafeInteger(input.valueAsNumber) ? input.valueAsNumber : null;
      });
    });
  }
  function format(value) {
    if (typeof value === 'boolean') return value ? 'Yes' : 'No';
    return Number.isFinite(value) ? money.format(value) : 'Incomplete';
  }
  function update() {
    var values = readValues();
    var fired = evaluate(flags, values);
    var incomplete = values.some(function (pair) { return pair.some(function (value) { return value === null || (typeof value === 'number' && !Number.isFinite(value)); }); });
    articles.forEach(function (article) {
      var index = flags.findIndex(function (flag) { return String(flag.id) === article.dataset.flagId; });
      if (index < 0) return;
      var active = fired.indexOf(flags[index].id) !== -1;
      article.hidden = !active;
      var comparison = article.querySelector('[data-comparison]');
      comparison.querySelectorAll('b').forEach(function (amount, i) {
        amount.textContent = format(values[index][i]);
      });
    });
    editors.forEach(function (editor, i) {
      var flag = flags.find(function (item) { return String(item.id) === editor.dataset.editorId; });
      if (!flag) return;
      var active = fired.indexOf(flag.id) !== -1;
      editor.classList.toggle('is-flagged', active);
      var state = editor.querySelector('[data-editor-state]');
      state.textContent = values[i].includes(null) ? 'Incomplete' : active ? 'Review' : '';
    });
    status.textContent = incomplete ? 'Complete the inputs to review this return' : fired.length + (fired.length === 1 ? ' question' : ' questions');
    clear.hidden = incomplete || fired.length > 0;
  }
  function loadCase(index) {
    if (!cases[index]) return;
    selected = index;
    controls.forEach(function (button) { button.setAttribute('aria-pressed', String(Number(button.dataset.caseIndex) === index)); });
    description.textContent = cases[index].description;
    flags.forEach(function (flag, flagIndex) {
      var editor = editors.find(function (item) { return item.dataset.editorId === String(flag.id); });
      fields(editor).forEach(function (input, fieldIndex) {
        var value = cases[index].values[flagIndex][fieldIndex];
        input.disabled = false;
        if (input.type === 'checkbox') input.checked = value;
        else input.value = value;
      });
    });
    update();
  }
  controls.forEach(function (button) {
    button.addEventListener('click', function () { loadCase(Number(button.dataset.caseIndex)); });
  });
  reset.addEventListener('click', function () { loadCase(selected); });
  editors.forEach(function (editor) {
    editor.addEventListener('input', update);
    editor.addEventListener('change', update);
  });
  articles.forEach(function (article) {
    var link = article.querySelector('a[href^="#t1-edit-"]');
    if (link) link.addEventListener('click', function (event) {
      var target = document.getElementById(link.getAttribute('href').slice(1));
      if (target) {
        event.preventDefault();
        target.open = true;
        target.scrollIntoView({block: 'center', behavior: 'instant'});
        var input = target.querySelector('input');
        if (input) input.focus();
      }
    });
  });
  loadCase(selected);
}(typeof window === 'undefined' ? globalThis : window));
