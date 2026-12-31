// Jeziora, szerokie rzeki i tereny zalewowe (#11, 2026-12-27): barwa samego terenu, żeby rzeźba pod spodem została widoczna.
// Siatkę robi woda.py: bajt 1, 2, 3 = zalewane raz na 500, 100, 10 lat, +4 = woda. Kwadraty 10 km co 4 m, z daleka przegląd całości co 32 m.
(function (g) {
  const pamiec = new Map();       // nazwa kwadratu -> { s: siatka albo null, gdy się wczytuje lub nie ma }
  let spis = null, adres = '', najwiecej = 12;
  async function rozpakuj(u) {
    const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status);
    return new Uint8Array(await new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
  }
  async function start(baza, kwadratow) {
    adres = baza + 'woda/'; najwiecej = kwadratow;
    const r = await fetch(adres + 'spis.json'); if (!r.ok) return false;
    const s = await r.json(); s.jest = new Set(s.kwadraty); s.przeglad.d = await rozpakuj(adres + 'przeglad.bin'); spis = s; return true;
  }
  // Kwadrat z pamięci; niewczytany zamawia i zwraca undefined. Pusty (bez wody) = null.
  function kwadrat(i, j) {
    const n = i + '_' + j; if (!spis.jest.has(n)) return null;
    let k = pamiec.get(n);
    if (k) { pamiec.delete(n); pamiec.set(n, k); return k.s || undefined; }      // przełożony na koniec = ostatnio używany
    k = { s: null }; pamiec.set(n, k); const b = spis.bok / spis.oczko;
    rozpakuj(adres + n + '.bin').then(d => { k.s = { d, x0: i * spis.bok, y1: (j + 1) * spis.bok, nx: b, ny: b, oczko: spis.oczko }; }, e => { console.error('Woda', e); k.s = { d: new Uint8Array(1), x0: 0, y1: 0, nx: 0, ny: 0, oczko: 1 }; });
    for (const [m, x] of pamiec) { if (pamiec.size <= najwiecej) break; if (x.s) pamiec.delete(m); }
    return undefined;
  }
  const czytaj = (s, x, y) => { const i = Math.floor((x - s.x0) / s.oczko), j = Math.floor((s.y1 - y) / s.oczko); return i >= 0 && j >= 0 && i < s.nx && j < s.ny ? s.d[j * s.nx + i] : 0; };
  // Strefa każdego punktu kawałka. (x, y): położenie początku kawałka w EPSG:2180, bok: jego rozmiar. undefined = kwadraty jeszcze się wczytują.
  function strefy(pos, x, y, bok) {
    const w = new Uint8Array(pos.length / 3), B = spis.bok;
    if (bok > B) { for (let i = 0, j = 0; j < w.length; i += 3, j++) w[j] = czytaj(spis.przeglad, x + pos[i], y + pos[i + 1]); return w; }
    const i0 = Math.floor(x / B), j0 = Math.floor(y / B), k = []; let czeka = false;
    for (let j = j0; j <= Math.floor((y + bok) / B); j++) for (let i = i0; i <= Math.floor((x + bok) / B); i++) { const s = kwadrat(i, j); if (s === undefined) czeka = true; else if (s) k.push(s); }
    if (czeka) return undefined;
    for (const s of k) for (let i = 0, j = 0; j < w.length; i += 3, j++) w[j] = w[j] || czytaj(s, x + pos[i], y + pos[i + 1]);
    return w;
  }
  // Uzupełnia widoczne kawałki, najwyżej `ms` na klatkę. Zwraca, ile zostało.
  function licz(chmura, ms) {
    if (!spis) return 0;
    const t = performance.now(), M = chmura.matrixWorld.elements; let zostalo = 0;
    for (const v of chmura.visibleNodes || []) {
      const n = v.geometryNode, geo = n && n.geometry, p = geo && geo.attributes.position; if (!p || geo.attributes.strefa || !p.count) continue;
      const b = n.boundingBox, w = performance.now() - t > ms ? undefined : strefy(p.array, b.min.x + M[12], b.min.y + M[13], b.max.x - b.min.x);
      if (!w) { zostalo++; continue; }
      const a = new p.constructor(w, 1, false); a.version = 1; geo.setAttribute('strefa', a);
    }
    return zostalo;
  }
  g.Woda = { start, strefy, licz, czytaj, ustawSpis: s => { spis = s; } };
  if (typeof module !== 'undefined') module.exports = g.Woda;
})(typeof window !== 'undefined' ? window : globalThis);
