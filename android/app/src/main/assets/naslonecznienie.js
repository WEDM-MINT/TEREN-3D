// Nasłonecznienie (#12, 2026-12-27). dla wybranej godziny widać, czy stok jest nachylony do Słońca, czy od niego.
// Plik mapki nie ma nachyleń, więc liczymy je z samych punktów kawałka (płaszczyzna wpasowana w okolicę), dopiero gdy widok jest włączony.
// Dzięki temu nie trzeba przerabiać 34 GB terenu. Cień rzucany przez sąsiednią górę nie jest liczony.
(function (g) {
  const POZIOM = 3;               // czwarty bajt normalnej: poziom kawałka, z którego pochodzi (dokładniejszy zastępuje zgrubny)
  // Siatka normalnych kawałka: oczko ok. 2 odstępy punktów, płaszczyzna z oczka i 8 sąsiadów (przy dziurach z 24).
  function siatka(pos) {
    const n = pos.length / 3; let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (let i = 0; i < pos.length; i += 3) { const x = pos[i], y = pos[i + 1]; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    const bok = Math.max(x1 - x0, y1 - y0, 0.01), k = Math.min(Math.max(Math.round(Math.sqrt(n) / 2), 2), 96), o = bok / k * 1.000001, S = new Float64Array(k * k * 9);
    for (let i = 0; i < pos.length; i += 3) {
      const x = (pos[i] - x0) / o, y = (pos[i + 1] - y0) / o, z = pos[i + 2] / o, s = ((x | 0) + (y | 0) * k) * 9;
      S[s]++; S[s + 1] += x; S[s + 2] += y; S[s + 3] += z; S[s + 4] += x * x; S[s + 5] += x * y; S[s + 6] += y * y; S[s + 7] += x * z; S[s + 8] += y * z;
    }
    const N = new Int8Array(k * k * 3), T = new Float64Array(9);
    const plaszczyzna = (cx, cy, r) => {
      T.fill(0);
      for (let y = Math.max(cy - r, 0); y <= Math.min(cy + r, k - 1); y++) for (let x = Math.max(cx - r, 0); x <= Math.min(cx + r, k - 1); x++) { const s = (x + y * k) * 9; for (let j = 0; j < 9; j++) T[j] += S[s + j]; }
      const m = T[0]; if (m < 4) return false;
      const xx = T[4] - T[1] * T[1] / m, xy = T[5] - T[1] * T[2] / m, yy = T[6] - T[2] * T[2] / m, xz = T[7] - T[1] * T[3] / m, yz = T[8] - T[2] * T[3] / m, d = xx * yy - xy * xy;
      if (d < 0.01 * (xx + yy) * (xx + yy)) return false;         // punkty w jednej linii: nachylenia w poprzek nie widać
      const a = (xz * yy - yz * xy) / d, b = (yz * xx - xz * xy) / d, l = 127 / Math.hypot(a, b, 1), q = (cx + cy * k) * 3;
      N[q] = Math.round(-a * l); N[q + 1] = Math.round(-b * l); N[q + 2] = Math.round(l); return true;
    };
    for (let y = 0; y < k; y++) for (let x = 0; x < k; x++) if (!plaszczyzna(x, y, 1)) plaszczyzna(x, y, 2);
    return { x0, y0, o, k, N };
  }
  // Wpisuje normalne z siatki do punktów, które leżą na niej i mają dotąd zgrubniejsze. dx, dy: przesunięcie punktów do układu siatki.
  function wpisz(pos, cel, s, poziom, dx, dy) {
    let zmian = 0;
    for (let i = 0, j = 0; i < pos.length; i += 3, j += 4) {
      if (cel[j + POZIOM] >= poziom) continue;
      const x = Math.floor((pos[i] + dx - s.x0) / s.o), y = Math.floor((pos[i + 1] + dy - s.y0) / s.o);
      if (x < 0 || y < 0 || x >= s.k || y >= s.k) continue;
      const q = (x + y * s.k) * 3; if (!s.N[q + 2]) continue;
      cel[j] = s.N[q]; cel[j + 1] = s.N[q + 1]; cel[j + 2] = s.N[q + 2]; cel[j + POZIOM] = poziom; zmian++;
    }
    return zmian;
  }
  // Liczy brakujące nachylenia widocznych kawałków, najwyżej `ms` na klatkę, żeby mapa się nie zacinała. Zwraca, ile zostało.
  function licz(chmura, ms) {
    const t = performance.now(); let zostalo = 0;
    for (const w of chmura.visibleNodes || []) {
      const n = w.geometryNode, geo = n && n.geometry, p = geo && geo.attributes.position; if (!p || geo.attributes.normal || !p.count) continue;
      if (performance.now() - t > ms) { zostalo++; continue; }
      const poziom = n.name.length, s = siatka(p.array), cel = new Int8Array(p.count * 4), Atr = p.constructor;
      wpisz(p.array, cel, s, poziom, 0, 0);
      const a = new Atr(cel, 4, true); a.version = 1; geo.setAttribute('normal', a);
      // Punkty zgrubnych kawałków leżą między dokładnymi: bez tej poprawki stok był nakrapiany barwą uśrednioną z całego grzbietu.
      for (let r = n.parent; r; r = r.parent) {
        const g2 = r.geometry, a2 = g2 && g2.attributes.normal; if (!a2) continue;
        if (wpisz(g2.attributes.position.array, a2.array, s, poziom, r.boundingBox.min.x - n.boundingBox.min.x, r.boundingBox.min.y - n.boundingBox.min.y)) a2.version++;
      }
    }
    return zostalo;
  }
  const STRONY = ['północ', 'północny wschód', 'wschód', 'południowy wschód', 'południe', 'południowy zachód', 'zachód', 'północny zachód'];
  const opis = (az, wys) => wys <= -8 ? 'Noc, Słońce pod horyzontem' : wys <= 0 ? (az < 180 ? 'Świt' : 'Zmierzch') + ', Słońce tuż pod horyzontem' : 'Słońce: ' + STRONY[Math.round(az / 45) % 8] + ', ' + (wys < 1 ? 'tuż nad horyzontem' : Math.round(wys) + ' st. nad horyzontem');
  g.Naslonecznienie = { siatka, wpisz, licz, opis };
  if (typeof module !== 'undefined') module.exports = g.Naslonecznienie;
})(typeof window !== 'undefined' ? window : globalThis);
