// Co zasłaniają góry (#10, 2026-12-26). przy zoomie w "Stań tutaj" las ma się wczytywać wcześniej, bo zbocza były łyse.
// Zmierzone: przy każdym powiększeniu wykorzystany był cały limit 10 mln punktów, także na miejsca za górami, do 100 km w głąb.
// Siatka co 100 m (najniższy i najwyższy punkt gruntu w oczku) powstaje z rzadkich punktów terenu, które i tak są w pamięci. Z niej dla
// miejsca kamery liczymy linię widnokręgu: w każdym kierunku, jak wysoko sięga teren bliższy niż dana odległość.
// Ostrożnie: zasłania tylko NAJNIŻSZY punkt oczka minus zapas, a zasłaniane jest dopiero to, co mieści się pod nim razem z drzewami.
(function (g, f) { if (typeof module === 'object') module.exports = f(); else g.Widnokrag = f(); })(this, function () {
  const OCZKO = 100, KIER = 1440, BLISKO = 150, KROK = 1.02, PIERSC = 335, ZAPAS_M = 8, DRZEWA = 60, NAJW = 1100;
  function nowy(minE, minN, maxE, maxN) {
    const nx = Math.ceil((maxE - minE) / OCZKO) + 1, ny = Math.ceil((maxN - minN) / OCZKO) + 1;
    return { minE, minN, nx, ny, dol: new Float32Array(nx * ny).fill(1e9), gora: new Float32Array(nx * ny).fill(-1e9), wersja: 0, oko: null, H: new Float32Array(KIER * PIERSC) };
  }
  // punkty: [x,y,z,x,y,z...] względem (E, N, Z)
  function dodaj(s, punkty, E, N, Z) {
    for (let k = 0; k < punkty.length; k += 3) {
      const i = Math.floor((punkty[k] + E - s.minE) / OCZKO), j = Math.floor((punkty[k + 1] + N - s.minN) / OCZKO);
      if (i < 0 || j < 0 || i >= s.nx || j >= s.ny) continue;
      const o = j * s.nx + i, z = punkty[k + 2] + Z;
      if (z < s.dol[o]) s.dol[o] = z; if (z > s.gora[o]) s.gora[o] = z;
    }
    s.wersja++;
  }
  function patrz(s, x, y, z) {
    s.oko = { x, y, z, wersja: s.wersja };
    for (let a = 0; a < KIER; a++) {
      const k = a / KIER * 2 * Math.PI, c = Math.cos(k), d = Math.sin(k); let m = -1e9, r = BLISKO;
      for (let p = 0; p < PIERSC; p++, r *= KROK) {
        const i = Math.floor((x + c * r - s.minE) / OCZKO), j = Math.floor((y + d * r - s.minN) / OCZKO);
        if (i >= 0 && j >= 0 && i < s.nx && j < s.ny) { const h = s.dol[j * s.nx + i]; if (h < 1e8) { const t = (h - ZAPAS_M - z) / r; if (t > m) m = t; } }
        s.H[a * PIERSC + p] = m;
      }
    }
  }
  function najwyzszy(s, x0, y0, x1, y1) {
    let m = -1e9;
    const i0 = Math.max(0, Math.floor((x0 - s.minE) / OCZKO) - 1), i1 = Math.min(s.nx - 1, Math.floor((x1 - s.minE) / OCZKO) + 1);
    const j0 = Math.max(0, Math.floor((y0 - s.minN) / OCZKO) - 1), j1 = Math.min(s.ny - 1, Math.floor((y1 - s.minN) / OCZKO) + 1);
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const h = s.gora[j * s.nx + i]; if (h > m) m = h; }
    return m;
  }
  // Czy prostokąt [x0..x1] x [y0..y1] z drzewami w całości chowa się za bliższym terenem.
  function zasloniety(s, x0, y0, x1, y1) {
    const o = s.oko; if (!o || x1 - x0 > NAJW) return false;
    const dx = (x0 + x1) / 2 - o.x, dy = (y0 + y1) / 2 - o.y, r = Math.hypot(x1 - x0, y1 - y0) / 2, d = Math.hypot(dx, dy), bl = d - r;
    if (bl < BLISKO * 2) return false;
    const h = najwyzszy(s, x0, y0, x1, y1); if (h < -1e8) return false;
    const w = h + DRZEWA - o.z, t = w / (w > 0 ? bl : d + r), p = Math.min(PIERSC - 1, Math.floor(Math.log(bl / BLISKO) / Math.log(KROK)) - 1); if (p < 0) return false;
    const sr = Math.atan2(dy, dx) / (2 * Math.PI) * KIER, pol = Math.asin(r / d) / (2 * Math.PI) * KIER;
    for (let a = Math.floor(sr - pol); a <= Math.ceil(sr + pol); a++) if (s.H[((a % KIER) + KIER) % KIER * PIERSC + p] <= t) return false;
    return true;
  }
  return { nowy, dodaj, patrz, zasloniety };
});
