(function () {
  function updateCharCount() {
    var textarea = document.getElementById('assumption-text');
    var counter = document.getElementById('char-count');
    if (!textarea || !counter) return;
    counter.textContent = textarea.value.length;
    textarea.addEventListener('input', function () {
      counter.textContent = this.value.length;
    });
  }

  function bindSortButtons() {
    var form = document.getElementById('analyze-form');
    var sortInput = document.getElementById('sort-input');
    if (!form || !sortInput) return;
    var buttons = document.querySelectorAll('.sort-button');
    buttons.forEach(function (button) {
      button.addEventListener('click', function () {
        var value = button.getAttribute('data-sort');
        if (!value) return;
        sortInput.value = value;
        if (typeof form.requestSubmit === 'function') {
          form.requestSubmit();
        } else {
          form.submit();
        }
      });
    });
  }

  function collectRowData(row) {
    var cells = row.querySelectorAll('td');
    if (!cells || cells.length < 8) return null;
    if (row.dataset.empty === 'true') return null;
    var assumption = cells[0].textContent.trim();
    if (!assumption) return null;
    var confidence = parseInt(cells[1].textContent.trim(), 10);
    var risk = parseInt(cells[2].textContent.trim(), 10);
    var priority = parseFloat(cells[3].textContent.trim());
    var test = cells[4].textContent.trim();
    var status = cells[5].textContent.trim();
    var owner = cells[6].textContent.trim();
    var due = cells[7].textContent.trim();

    return {
      assumption: assumption,
      confidence: Number.isFinite(confidence) ? confidence : cells[1].textContent.trim(),
      risk: Number.isFinite(risk) ? risk : cells[2].textContent.trim(),
      priority: Number.isFinite(priority) ? priority : cells[3].textContent.trim(),
      test: test,
      status: status,
      owner: owner,
      due: due
    };
  }

  function bindExportForm() {
    var exportForm = document.getElementById('export-form');
    var exportInput = document.getElementById('export-rows-input');
    var table = document.getElementById('results-table');
    if (!exportForm || !exportInput || !table) return;

    exportForm.addEventListener('submit', function (event) {
      var rows = [];
      table.querySelectorAll('tbody tr').forEach(function (row) {
        var data = collectRowData(row);
        if (data) {
          rows.push(data);
        }
      });
      if (!rows.length) {
        exportInput.value = '';
        return;
      }
      try {
        exportInput.value = JSON.stringify(rows);
      } catch (err) {
        event.preventDefault();
        console.error('Failed to serialise rows', err);
      }
    });
  }

  document.addEventListener('DOMContentLoaded', function () {
    updateCharCount();
    bindSortButtons();
    bindExportForm();
  });
})();
