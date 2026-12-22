// Infectorium settings. Paste your free Cesium ion key between the quotes to switch on Photoreal 3D cities.
window.INFECTORIUM_CONFIG = { ionToken: 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJub25jZSI6ImVuUjhiQVA2Xy04eHBlZEkiLCJqdGkiOiI5NTE3NmM3OS03M2U3LTRjZWYtOGU1MS00ODg1OTEzZDQ3NzEiLCJpZCI6NTYzMTU5LCJpc3MiOiJodHRwczovL2FwaS5jZXNpdW0uY29tIiwiYXVkIjoidW5kZWZpbmVkX2RlZmF1bHQiLCJpYXQiOjE3OTY0ODgxMzR9.NFCrdRdlEBflssffjstsCYquPtMs9GSKqTnv2fMWyBU' };

// Data refreshed several times a day is read from the live-data branch, so a refresh needs no redeploy.
// If that is unreachable, the copy shipped with the site (refreshed three times a week) is used.
window.INF_LIVE = f => fetch('https://raw.githubusercontent.com/jaideeprao22/Infectorium/live-data/site/data/' + f, { signal: AbortSignal.timeout(8000) }).then(r => { if (!r.ok) throw r; return r.json(); })
  .catch(() => fetch('data/' + f).then(r => { if (!r.ok) throw r; return r.json(); }));
