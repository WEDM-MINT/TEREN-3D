// Niebo nad terenem (zgł. #10, 2026-12-26). uproszczona mapa nieba dla wybranej daty i godziny.
// Same obliczenia i rysowanie na zwykłym canvasie, bez Potree - dzięki temu test_niebo.js sprawdza je bez przeglądarki.
// Kierunki to wektory [E, N, góra]. Canvas leży POD mapą 3D, więc góry i drzewa same zasłaniają gwiazdy.
(function (g, f) { if (typeof module !== 'undefined') module.exports = f(require('./astronomy.js'), require('./niebo_dane.js')); else g.Niebo = f(g.Astronomy, g.NIEBO_DANE); })(typeof window !== 'undefined' ? window : this, function (A, D) {
  'use strict';
  const DEG = Math.PI / 180;
  const wektor = (ra, dec) => [Math.cos(dec * DEG) * Math.cos(ra * DEG), Math.cos(dec * DEG) * Math.sin(ra * DEG), Math.sin(dec * DEG)];
  const zAz = (az, h) => [Math.cos(h * DEG) * Math.sin(az * DEG), Math.cos(h * DEG) * Math.cos(az * DEG), Math.sin(h * DEG)];
  const iloczyn = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const wysokosc = v => Math.asin(Math.max(-1, Math.min(1, v[2]))) / DEG;
  const azymut = v => (Math.atan2(v[0], v[1]) / DEG + 360) % 360;

  const N = D.gwiazdy.length / 4, G = new Float64Array(N * 3), MAG = new Float32Array(N), BARWA = [];
  // barwa gwiazdy z wskaźnika B-V: niebieskawe, białe, żółte, pomarańczowe
  const barwa = bv => bv < 0 ? '#b4ccff' : bv < 0.4 ? '#e2eaff' : bv < 0.8 ? '#fff8ea' : bv < 1.2 ? '#ffe2b4' : '#ffc890';
  for (let i = 0; i < N; i++) { G.set(wektor(D.gwiazdy[4 * i], D.gwiazdy[4 * i + 1]), 3 * i); MAG[i] = D.gwiazdy[4 * i + 2]; BARWA.push(barwa(D.gwiazdy[4 * i + 3])); }
  const LINIE = D.linie.map(l => l.map(p => wektor(p[0], p[1]))), NAZWY = D.nazwy.map(n => ({ t: n[0], v: wektor(n[1], n[2]), r: n[3] }));
  const PLANETY = [['Mercury', 'Merkury', '#d8cfc4'], ['Venus', 'Wenus', '#fffbe8'], ['Mars', 'Mars', '#ff9a68'], ['Jupiter', 'Jowisz', '#ffefd0'], ['Saturn', 'Saturn', '#f4dd9c']];

  // zbieznosc [st.]: o tyle północ siatki 1992 różni się od prawdziwej (mapa 3D jest w siatce); azymut siatki = prawdziwy - zbieżność
  function stan(data, lat, lon, zbieznosc) {
    const t = A.MakeTime(data), ob = new A.Observer(lat, lon, 500), cz = Math.cos(zbieznosc * DEG), sz = Math.sin(zbieznosc * DEG);
    const siatka = v => [v[0] * cz - v[1] * sz, v[0] * sz + v[1] * cz, v[2]];
    const R = A.Rotation_EQJ_HOR(t, ob).rot;            // wynik biblioteki: x = północ, y = zachód, z = góra
    const obroc = (x, y, z) => siatka([-(R[0][1] * x + R[1][1] * y + R[2][1] * z), R[0][0] * x + R[1][0] * y + R[2][0] * z, R[0][2] * x + R[1][2] * y + R[2][2] * z]);
    const cialo = nazwa => { const e = A.Equator(nazwa, t, ob, true, true), h = A.Horizon(t, ob, e.ra, e.dec, 'normal'); return siatka(zAz(h.azimuth, h.altitude)); };
    const slonce = cialo('Sun'), ks = A.Illumination('Moon', t);
    return { data, obroc, slonce, wysSlonca: wysokosc(slonce), ksiezyc: { v: cialo('Moon'), faza: ks.phase_fraction, rosnie: A.MoonPhase(t) < 180 },
      planety: PLANETY.map(([b, t2, k]) => ({ t: t2, barwa: k, v: cialo(b), mag: A.Illumination(b, t).mag })) };
  }
  // Załamanie w powietrzu podnosi gwiazdy przy horyzoncie do pół stopnia (Słońce i planety mają je już z biblioteki).
  function zalam(v) {
    if (v[2] > 0.35 || v[2] < -0.3) return v;       // -0.3, bo przy -0.02 gwiazda tuż pod horyzontem przeskakiwała o pół stopnia
    const h = wysokosc(v), h2 = (h + A.Refraction('normal', h)) * DEG, p = Math.hypot(v[0], v[1]) || 1, k = Math.cos(h2) / p;
    return [v[0] * k, v[1] * k, Math.sin(h2)];
  }

  function tabela(T, x) {
    if (x <= T[0][0]) return T[0].slice(1);
    for (let i = 1; i < T.length; i++) if (x <= T[i][0]) { const k = (x - T[i - 1][0]) / (T[i][0] - T[i - 1][0]); return T[i].slice(1).map((b, j) => T[i - 1][j + 1] + (b - T[i - 1][j + 1]) * k); }
    return T[T.length - 1].slice(1);
  }
  // wysokość Słońca -> barwa nieba nad głową (3) i przy horyzoncie (3); druga tabela: najsłabsza widoczna gwiazda
  const TLO = [[-18, 4, 6, 16, 12, 17, 34], [-12, 8, 12, 34, 26, 36, 66], [-6, 22, 34, 76, 112, 92, 92], [0, 56, 94, 156, 236, 172, 112], [6, 68, 124, 200, 190, 210, 230], [20, 60, 120, 205, 170, 205, 235]];
  const GRANICA = [[-18, 6], [-12, 5], [-6, 2], [-3, -1.5], [0, -3.5], [6, -5]];
  const najslabsza = h => tabela(GRANICA, h)[0];

  // "Tylko jasne" (2026-12-26: zostawić to, co faktycznie mocno widać). 2,8 mag to gwiazdy Oriona, Wielkiego Wozu
  // (bez najsłabszej), Kasjopei. Przy horyzoncie światło idzie przez więcej powietrza i słabnie, więc nisko zostają tylko najjaśniejsze.
  const JASNE = 2.8;
  const przygaszenie = sinH => 0.25 * (1 / (Math.max(0, sinH) + 0.025 * Math.exp(-11 * Math.max(0, sinH))) - 1);     // [mag], wzór Rozenberga
  let koncowki = null;        // jasność gwiazdy na każdym końcu linii gwiazdozbioru
  function jasnosciLinii() {
    if (!koncowki) koncowki = LINIE.map(l => l.map(q => { let n = 0.9999, m = 99; for (let i = 0; i < N; i++) { const d = q[0] * G[3 * i] + q[1] * G[3 * i + 1] + q[2] * G[3 * i + 2]; if (d > n) { n = d; m = MAG[i]; } } return m; }));
    return koncowki;
  }

  // Z góry widać niebo także poniżej poziomu (#10, 2026-12-27: gwiazdy i planety "wyskakują znikąd").
  // Widoczność obiektu: do połowy głębokości d [st.] pełna, niżej łagodnie gaśnie. d = 0 (dolina): dopiero nad horyzontem.
  function widocznosc(sinH, d) {
    if (sinH >= 0) return 1; if (!d) return 0;
    return Math.max(0, Math.min(1, 2 + 2 * Math.asin(Math.max(-1, sinH)) / DEG / d));
  }
  // rzut(v) -> [x, y] albo null, gdy kierunek jest za kamerą. o = {W, H, f (ogniskowa w px), pitch, jasne, nizej (ile stopni pod horyzontem jeszcze widać)}
  function rysuj(c, s, rzut, o) {
    const d0 = o.nizej || 0, wid = v => widocznosc(v[2], d0);
    const { W, H, f, pitch } = o, k = tabela(TLO, s.wysSlonca), noc = s.wysSlonca < -4, lim = Math.min(najslabsza(s.wysSlonca), o.jasne ? JASNE : 99);
    const slaba = (mag, v) => o.jasne && mag + przygaszenie(v[2]) > lim, kon = o.jasne ? jasnosciLinii() : null, przyLiniach = [];
    const yWys = h => H / 2 - f * Math.tan(Math.max(-1.5, Math.min(1.5, h * DEG - pitch)));     // kamera nie ma przechyłu, więc horyzont jest poziomy
    const g0 = c.createLinearGradient(0, 0, 0, H);
    for (const h of [90, 60, 40, 25, 14, 6, 0]) {
      const y = yWys(h) / H, u = Math.pow(1 - h / 90, 4);
      if (y >= 0 && y <= 1) g0.addColorStop(y, kolor(k, u));
    }
    const wysNaEkranie = y => (pitch + Math.atan((H / 2 - y) / f)) / DEG, odZenitu = h => Math.pow(1 - Math.max(0, 90 - Math.abs(90 - h)) / 90, 4);
    g0.addColorStop(0, kolor(k, odZenitu(wysNaEkranie(0)))); g0.addColorStop(1, kolor(k, odZenitu(wysNaEkranie(H))));
    c.fillStyle = g0; c.fillRect(0, 0, W, H);
    const naEkranie = p => p && p[0] > -40 && p[0] < W + 40 && p[1] > -40 && p[1] < H + 40;
    const zajete = [];
    function napis(t, x, y, px, barwaT, zawsze) {
      c.font = px + 'px sans-serif'; const w = c.measureText(t).width / 2 + 4;
      if (!zawsze && zajete.some(z => Math.abs(z[0] - x) < z[2] + w && Math.abs(z[1] - y) < z[3] + px / 2 + 3)) return;
      zajete.push([x, y, w, px / 2 + 3]); c.fillStyle = barwaT; c.fillText(t, x, y);
    }
    c.textAlign = 'center'; c.textBaseline = 'middle';
    let ile = 0;
    if (noc) {
      c.strokeStyle = 'rgba(130,170,240,0.55)'; c.lineWidth = 1; c.beginPath();
      LINIE.forEach((l, nr) => { let a = null; l.forEach((q, j) => { const v = zalam(s.obroc(q[0], q[1], q[2])), p = (v[2] > -0.05 || wid(v) > 0.5) && !(kon && slaba(kon[nr][j], v)) ? rzut(v) : null; if (kon && a && p) przyLiniach.push(v); if (a && p && (naEkranie(a) || naEkranie(p))) { c.moveTo(a[0], a[1]); c.lineTo(p[0], p[1]); } a = p; }); });
      c.stroke();
    }
    const podpisy = [];
    for (let i = 0; i < N && MAG[i] <= lim; i++) {
      const v = zalam(s.obroc(G[3 * i], G[3 * i + 1], G[3 * i + 2])); const al = wid(v); if (!al || slaba(MAG[i], v)) continue;
      const p = rzut(v); if (!naEkranie(p)) continue;
      const r = Math.max(0.8, 4 - 0.62 * MAG[i]); ile++;
      c.fillStyle = BARWA[i]; c.globalAlpha = al * Math.min(1, 0.6 + (lim - MAG[i]) * 0.25);
      if (r < 1.1) c.fillRect(p[0] - r, p[1] - r, 2 * r, 2 * r); else { c.beginPath(); c.arc(p[0], p[1], r, 0, 7); c.fill(); }
      if (D.podpisy[i]) podpisy.push([D.podpisy[i], p]);
    }
    c.globalAlpha = 1;
    const ps = s.slonce[2] > -0.02 || wid(s.slonce) ? rzut(s.slonce) : null; c.globalAlpha = Math.max(wid(s.slonce), s.slonce[2] > -0.02 ? 1 : 0);
    if (naEkranie(ps)) {
      const r = Math.max(13, f * 0.2665 * DEG), a = c.createRadialGradient(ps[0], ps[1], r, ps[0], ps[1], r * 5);
      a.addColorStop(0, 'rgba(255,240,190,0.7)'); a.addColorStop(1, 'rgba(255,240,190,0)'); c.fillStyle = a; c.beginPath(); c.arc(ps[0], ps[1], r * 5, 0, 7); c.fill();
      c.fillStyle = '#fff6cf'; c.beginPath(); c.arc(ps[0], ps[1], r, 0, 7); c.fill(); napis('Słońce', ps[0], ps[1] + r + 12, 14, '#fff');
    }
    const ks = s.ksiezyc, pk = ks.v[2] > -0.02 || wid(ks.v) ? rzut(ks.v) : null; c.globalAlpha = Math.max(wid(ks.v), ks.v[2] > -0.02 ? 1 : 0);
    if (naEkranie(pk)) {
      const r = Math.max(11, f * 0.259 * DEG), d = iloczyn(s.slonce, ks.v), q = s.slonce.map((x, i) => x - d * ks.v[i]), dl = Math.hypot(...q) || 1;
      const p2 = rzut(ks.v.map((x, i) => x + 0.01 * q[i] / dl)) || pk;        // mały krok w stronę Słońca: tam jest oświetlony brzeg
      c.save(); c.translate(pk[0], pk[1]); c.rotate(Math.atan2(p2[1] - pk[1], p2[0] - pk[0]));
      c.fillStyle = noc ? '#23262e' : 'rgba(255,255,255,0.12)'; c.beginPath(); c.arc(0, 0, r, 0, 7); c.fill();
      c.fillStyle = '#f6f2e2'; c.beginPath(); c.arc(0, 0, r, -Math.PI / 2, Math.PI / 2); c.ellipse(0, 0, r * Math.abs(1 - 2 * ks.faza), r, 0, Math.PI / 2, -Math.PI / 2, ks.faza < 0.5); c.fill(); c.restore();
      napis('Księżyc ' + Math.round(ks.faza * 100) + '%', pk[0], pk[1] + r + 12, 14, '#fff');
    }
    for (const pl of s.planety) {
      c.globalAlpha = wid(pl.v); if (!c.globalAlpha || pl.mag > lim || slaba(pl.mag, pl.v)) continue;
      const p = rzut(pl.v); if (!naEkranie(p)) continue;
      const r = Math.max(3, 4.2 - 0.6 * pl.mag); c.fillStyle = pl.barwa; c.beginPath(); c.arc(p[0], p[1], r, 0, 7); c.fill(); napis(pl.t, p[0], p[1] + r + 11, 14, '#ffd98a');
    }
    c.globalAlpha = 1;
    for (const [t, p] of podpisy) napis(t, p[0], p[1] + 13, 12, '#cfd8ea');
    if (noc) for (const n of NAZWY) {
      const v = s.obroc(...n.v); if (v[2] < 0.03 || (kon && !przyLiniach.some(l => iloczyn(l, v) > 0.978))) continue;      // nazwa tylko przy narysowanych liniach (12 st.)
      const p = rzut(v); if (naEkranie(p)) napis(n.t, p[0], p[1], n.r < 2 ? 14 : 12, 'rgba(140,178,245,0.85)');
    }
    // Pod horyzontem ciemno, żeby gwiazdy nie prześwitywały między punktami terenu.
    // Z wysoka ciemność zaczyna się niżej i przechodzi stopniowo, ale nie przykrywa obiektów, które mają być jeszcze widoczne.
    const dol = noc ? '10,13,12' : '57,66,58', y1 = yWys(-0.5 * d0), y2 = yWys(-d0);
    if (y2 > y1) { const g = c.createLinearGradient(0, y1, 0, y2); g.addColorStop(0, `rgba(${dol},0)`); g.addColorStop(1, `rgb(${dol})`); c.fillStyle = g; c.fillRect(0, y1, W, y2 - y1); }
    if (y2 < H) { c.fillStyle = `rgb(${dol})`; c.fillRect(0, Math.max(0, y2), W, H); }
    [['Pn', 0], ['PnW', 45], ['W', 90], ['PdW', 135], ['Pd', 180], ['PdZ', 225], ['Z', 270], ['PnZ', 315]].forEach(([t, a]) => { const p = rzut(zAz(a, 0)); if (naEkranie(p)) napis(t, p[0], p[1] - 14, 15, '#ffb27a', true); });
    return { gwiazd: ile, noc, napisow: zajete.length };
  }
  const kolor = (k, u) => 'rgb(' + [0, 1, 2].map(i => Math.round(k[i] + (k[i + 3] - k[i]) * u)).join(',') + ')';
  return { stan, rysuj, widocznosc, zalam, wysokosc, azymut, najslabsza, wektor, zAz };
});
