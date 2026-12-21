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
  var tieoutRoot = document.getElementById('t1-tieout');
  var money = new Intl.NumberFormat('en-CA', { style: 'currency', currency: 'CAD', maximumFractionDigits: 0 });
  function signed(n) {
    var v = money.format(Math.abs(n));
    if (n < 0) return '−' + v;
    if (n > 0) return '+' + v;
    return v;
  }
  function renderTieout(tie) {
    if (!tieoutRoot || !tie) return;
    var slipRows = tie.slips.map(function (s) {
      return '<tr><td>' + s.form + '</td><td>' + s.issuer + '</td><td>' + s.line + '</td><td class="num">' + money.format(s.dollars) + '</td></tr>';
    }).join('');
    var lineRows = tie.lines.map(function (row) {
      return '<tr' + (row.material ? ' class="is-open"' : '') + '><th scope="row">' + row.line + ' <span>' + row.name + '</span></th><td class="num">' + money.format(row.support) + '</td><td class="num">' + money.format(row.reported) + '</td><td class="num">' + signed(row.diff) + '</td><td>' + (row.material ? 'Material' : 'Ties') + '</td></tr>';
    }).join('');
    var examples = [];
    tie.lines.forEach(function (row) {
      if (!row.diff) return;
      examples.push('Line ' + row.line + ': slips support ' + money.format(row.support) + ', the return reports ' + money.format(row.reported) + ', difference ' + signed(row.diff) + '. The absolute difference is ' + (row.material ? 'at or above' : 'below') + ' the ' + money.format(tie.materiality) + ' materiality threshold.');
    });
    if (tie.diff_15000) examples.push('Line 15000: slips support ' + money.format(tie.support_15000) + ', the return reports ' + money.format(tie.report_15000) + ', difference ' + signed(tie.diff_15000) + '.');
    if (typeof tie.entered_15000 === 'number' && tie.entered_15000 !== tie.report_15000) examples.push('The entered line 15000 is ' + money.format(tie.entered_15000) + ', while the reported income lines foot to ' + money.format(tie.report_15000) + '.');
    if (!examples.length) examples.push('Every reconstructed income line ties. Other review questions may still open.');
    var netNote = (tie.net_support_raw < 0 || tie.net_report_raw < 0) ? ' Line 23600 is entered as zero when the subtraction is negative; the negative amount is kept for later credit calculations.' : '';
    tieoutRoot.innerHTML = '<section class="t1-tieout" aria-labelledby="t1-tieout-heading"><h2 id="t1-tieout-heading">Slip-to-return tie-out</h2><p>These figures are illustrative and synthetic. Materiality for this review is ' + money.format(tie.materiality) + '. The diagnostic computes lines 10100, 11500 and 12100, then line 15000, line 23600 and line 26000. It does not compute federal or Ontario tax payable. Line 26000 is the taxable income used for federal tax and, except Quebec, for provincial tax. Editing a return input recomputes the tie-out.</p><div class="t1-scroll"><table class="t1-table"><caption>Slips supporting this return</caption><thead><tr><th>Slip</th><th>Issuer</th><th>Line</th><th class="num">Amount</th></tr></thead><tbody>' + slipRows + '</tbody><tfoot><tr><th colspan="3">Supported total income</th><td class="num">' + money.format(tie.support_15000) + '</td></tr></tfoot></table></div><div class="t1-scroll"><table class="t1-table"><caption>Federal income lines against the slips</caption><thead><tr><th>Line</th><th class="num">Slips support</th><th class="num">Return reports</th><th class="num">Difference</th><th>Materiality</th></tr></thead><tbody>' + lineRows + '</tbody><tfoot><tr><th>15000 Total income</th><td class="num">' + money.format(tie.support_15000) + '</td><td class="num">' + money.format(tie.report_15000) + '</td><td class="num">' + signed(tie.diff_15000) + '</td><td>' + (tie.material_15000 ? 'Material' : 'Ties') + '</td></tr></tfoot></table></div><div class="t1-scroll"><table class="t1-table"><caption>Net income and taxable income</caption><thead><tr><th>Step</th><th class="num">Supported</th><th class="num">Reported</th></tr></thead><tbody><tr><th scope="row">Deductions on lines 20800, 20805 and 21000</th><td class="num">' + money.format(tie.ded_sum) + '</td><td class="num">' + money.format(tie.ded_sum) + '</td></tr><tr><th scope="row">23600 Net income</th><td class="num">' + money.format(tie.net_support) + '</td><td class="num">' + money.format(tie.net_report) + '</td></tr><tr><th scope="row">26000 Taxable income</th><td class="num">' + money.format(tie.tax_support) + '</td><td class="num">' + money.format(tie.tax_report) + '</td></tr></tbody></table></div><h3>Worked discrepancies</h3><ol class="t1-examples">' + examples.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ol><p>Supported taxable income is ' + money.format(tie.tax_support) + '. Reported taxable income is ' + money.format(tie.tax_report) + '. Difference ' + signed(tie.diff_26000) + '.' + netNote + '</p></section>';
  }
  function liveTieout(caseObj, values) {
    var base = caseObj.tieout;
    if (!base || values.some(function (pair) { return pair.some(function (value) { return value === null || (typeof value === 'number' && !Number.isFinite(value)); }); })) return base;
    var names = { '10100': 'Employment income', '11500': 'Other pensions and superannuation', '12100': 'Interest and other investment income' };
    var support = { '10100': values[0][0], '11500': 0, '12100': values[1][0] };
    var reported = { '10100': values[0][1], '11500': 0, '12100': values[1][1] };
    base.slips.forEach(function (slip) {
      if (slip.line === '11500') support['11500'] += slip.dollars;
    });
    base.lines.forEach(function (row) {
      if (row.line === '11500') reported['11500'] = row.reported;
    });
    var lines = [];
    ['10100', '11500', '12100'].forEach(function (line) {
      if (!support[line] && !reported[line]) return;
      var diff = reported[line] - support[line];
      lines.push({ line: line, name: names[line], support: support[line], reported: reported[line], diff: diff, material: Math.abs(diff) >= data.materiality });
    });
    var support15000 = support['10100'] + support['11500'] + support['12100'];
    var report15000 = reported['10100'] + reported['11500'] + reported['12100'];
    var entered15000 = values[9][1];
    var dedSum = values[6][0] + values[7][0] + values[2][0];
    var netSupportRaw = support15000 - dedSum;
    var netReportRaw = report15000 - dedSum;
    var netSupport = Math.max(0, netSupportRaw);
    var netReport = Math.max(0, netReportRaw);
    var taxSupport = Math.max(0, netSupport - (base.line_25700 || 0));
    var taxReport = Math.max(0, netReport - (base.line_25700 || 0));
    return {
      slips: base.slips, lines: lines, support_15000: support15000, report_15000: report15000,
      diff_15000: report15000 - support15000, material_15000: Math.abs(report15000 - support15000) >= data.materiality,
      deductions: { '20800': values[6][0], '20805': values[7][0], '21000': values[2][0] },
      ded_sum: dedSum, line_25700: base.line_25700 || 0,
      net_support_raw: netSupportRaw, net_report_raw: netReportRaw,
      net_support: netSupport, net_report: netReport,
      tax_support: taxSupport, tax_report: taxReport, diff_26000: taxReport - taxSupport,
      materiality: data.materiality, entered_15000: entered15000
    };
  }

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
    renderTieout(liveTieout(cases[selected], values));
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
