/**
 * TFExport — client-side export for tool results.
 * Supports JSON, CSV, and Excel (XML Spreadsheet 2003 / .xls — no library needed).
 */
window.TFExport = (function () {
  'use strict';

  // ── Public API ─────────────────────────────────────────────────────────────
  function download(slug, format) {
    const data = window._tfExportData && window._tfExportData[slug];
    if (!data) { TFToast.show('No results to export yet.', 'danger'); return; }

    const ts = new Date().toISOString().slice(0, 16).replace('T', '_').replace(':', '-');
    const filename = slug + '_' + ts;

    if      (format === 'json')  exportJson(data, filename);
    else if (format === 'csv')   exportCsv(data, slug, filename);
    else if (format === 'excel') exportExcel(data, slug, filename);
  }

  // ── Download helper ────────────────────────────────────────────────────────
  function triggerDownload(content, filename, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href     = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(url); a.remove(); }, 1000);
    TFToast.show('Download started.', 'success', 2500);
  }

  // ── JSON ───────────────────────────────────────────────────────────────────
  function exportJson(data, filename) {
    triggerDownload(JSON.stringify(data, null, 2), filename + '.json', 'application/json');
  }

  // ── CSV ────────────────────────────────────────────────────────────────────
  function csvCell(val) {
    const s = String(val === null || val === undefined ? '' : val);
    return (s.includes(',') || s.includes('"') || s.includes('\n') || s.includes('\r'))
      ? '"' + s.replace(/"/g, '""') + '"'
      : s;
  }

  function buildCsv(rows) {
    return rows.map(r => r.map(csvCell).join(',')).join('\r\n');
  }

  function exportCsv(data, slug, filename) {
    triggerDownload(buildCsv(toRows(data, slug)), filename + '.csv', 'text/csv;charset=utf-8;');
  }

  // ── Excel — XML Spreadsheet 2003 (.xls) — no external library ─────────────
  function xmlEsc(val) {
    return String(val === null || val === undefined ? '' : val)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function exportExcel(data, slug, filename) {
    const rows = toRows(data, slug);

    const xmlRows = rows.map((row, ri) =>
      '<Row>' + row.map(cell => {
        const isNum = ri > 0 && cell !== '' && cell !== null && !isNaN(cell);
        return isNum
          ? `<Cell><Data ss:Type="Number">${cell}</Data></Cell>`
          : `<Cell><Data ss:Type="String">${xmlEsc(cell)}</Data></Cell>`;
      }).join('') + '</Row>'
    ).join('\n      ');

    const xml = `<?xml version="1.0" encoding="UTF-8"?>
<?mso-application progid="Excel.Sheet"?>
<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"
 xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">
  <Worksheet ss:Name="${xmlEsc(slug)}">
    <Table>
      ${xmlRows}
    </Table>
  </Worksheet>
</Workbook>`;

    triggerDownload(xml, filename + '.xls', 'application/vnd.ms-excel');
  }

  // ── Row builders — one per tool ────────────────────────────────────────────
  function toRows(data, slug) {
    switch (slug) {
      case 'regex-tester':
        return [
          ['#', 'Match', 'Start', 'End', 'Groups'],
          ...(data.matches || []).map((m, i) => [
            i + 1, m.match, m.start, m.end,
            (m.groups || []).filter(g => g !== null).join(' | ')
          ])
        ];

      case 'password-generator':
        return [
          ['#', 'Password'],
          ...(data.passwords || []).map((p, i) => [i + 1, p])
        ];

      case 'hash-generator': {
        const header = [data.hmac_mode ? 'Algorithm' : 'Algorithm', data.hmac_mode ? 'HMAC Hash' : 'Hash'];
        return [header, ...Object.entries(data.hashes || {})];
      }

      case 'base64':
        return [
          ['Field', 'Value'],
          ['Mode',    data.mode],
          ['Variant', data.variant],
          ['Input',   data.input],
          ['Result',  data.result],
        ];

      case 'jwt-decoder': {
        const rows = [['Section', 'Key', 'Value']];
        Object.entries(data.header  || {}).forEach(([k, v]) => rows.push(['Header',     k, typeof v === 'object' ? JSON.stringify(v) : v]));
        Object.entries(data.payload || {}).forEach(([k, v]) => rows.push(['Payload',    k, typeof v === 'object' ? JSON.stringify(v) : v]));
        rows.push(['Signature', '—', data.signature || '']);
        Object.entries(data.time_claims || {}).forEach(([k, v]) => rows.push(['Time Claim', k, v]));
        return rows;
      }

      default:
        return [['key', 'value'], ...Object.entries(data)];
    }
  }

  return { download };
})();
