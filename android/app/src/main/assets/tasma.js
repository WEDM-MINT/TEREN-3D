// Pionowa taśma czasu (#14, 2026-12-27). godzinę przewijać bez końca, dzień i noc na przemian, i móc puścić to jak film.
// Taśma idzie za palcem (niżej = później), po puszczeniu jeszcze chwilę jedzie; kółko myszy też przewija:
// wolno co 1 minutę, szybko coraz większym krokiem, zawsze płynnie (2026-12-27).
(function (g) {
  const GODZINA = 3600000, MINUTA = 60000, PX = 30, TARCIE = 3, DOJAZD = 10;       // 30 px na godzinę; rozpęd maleje e razy co 1/3 s
  // Ruch bez ekranu, żeby dał się sprawdzić testem: czas w ms, predkosc w ms czasu mapy na 1 s zegara.
  function ruch() {
    const r = { predkosc: 0, film: 0, trzyma: false, zapas: 0, v: 0 }; let slad = [];
    r.stop = () => { r.predkosc = r.film = r.zapas = 0; slad = []; };
    // Ząbki kółka (mogą być ułamkowe: MX Master) w chwili t [ms]. Do ok. 5 ząbków na sekundę krok to 1 minuta, potem rośnie z kwadratem tempa, najwyżej do godziny.
    r.kolko = (n, t) => {
      if (n * r.zapas < 0 || slad.length && n * slad[0][1] < 0) { r.zapas = 0; slad = []; }      // zmiana kierunku działa od razu
      r.film = r.predkosc = 0; slad = slad.filter(s => t - s[0] < 300); slad.push([t, n]);
      const tempo = Math.abs(slad.reduce((a, s) => a + s[1], 0)) / 0.3;
      r.zapas += n * MINUTA * Math.min(60, Math.max(1, (tempo / 5) ** 2));
    };
    r.krok = dt => {                  // -> o ile ms przesunąć czas mapy w tej klatce
      if (r.trzyma) return 0;
      if (r.film) { r.v = r.v ? r.v + (r.film - r.v) * (1 - Math.exp(-5 * dt)) : r.film; return r.v * dt; }      // zmiana tempa w trakcie: łagodnie, bez szarpnięcia
      r.v = 0;
      if (r.zapas) {                  // pełne milisekundy, bo Date obcina ułamki i po ząbku brakowałoby do pełnej minuty
        let o = Math.round(r.zapas * (1 - Math.exp(-DOJAZD * dt))); if (Math.abs(r.zapas) < 1500 || !o) o = Math.round(r.zapas);
        r.zapas -= o; if (Math.abs(r.zapas) < 1) r.zapas = 0; return o;
      }
      if (!r.predkosc) return 0;
      const v = r.predkosc, o = v * (1 - Math.exp(-TARCIE * dt)) / TARCIE; r.predkosc = v * Math.exp(-TARCIE * dt);
      if (Math.abs(r.predkosc) < GODZINA / 30) r.predkosc = 0;
      return o;
    };
    return r;
  }
  // o: { czas() -> ms, przesun(ms), slonce(ms) -> wysokość Słońca w stopniach, barwa(wysokość) -> kolor tła }
  function tasma(c, o) {
    const r = ruch(); let y = 0, t = 0, slad = [];
    const px = PX / GODZINA;
    c.addEventListener('pointerdown', e => { e.preventDefault(); c.setPointerCapture(e.pointerId); r.stop(); r.trzyma = true; y = e.clientY; slad = [[e.timeStamp, y]]; if (o.zlapana) o.zlapana(); });
    c.addEventListener('pointermove', e => { if (!r.trzyma) return; o.przesun((y - e.clientY) / px); y = e.clientY; const n = e.timeStamp; slad.push([n, y]);      // chwila ruchu palca, nie obsługi: przy wolnej klatce ginął rozpęd (2026-12-27)
      slad = slad.filter(s => n - s[0] < 120); });
    const pusc = e => {
      if (!r.trzyma) return; r.trzyma = false;
      const n = e.timeStamp; slad = slad.filter(s => n - s[0] < 120); if (slad.length < 2) return;
      const a = slad[0], b = slad[slad.length - 1], dt = Math.max(b[0] - a[0], 16) / 1000; if (Math.abs(b[1] - a[1]) > 4) r.predkosc = (a[1] - b[1]) / px / dt;
    };
    c.addEventListener('pointerup', pusc); c.addEventListener('pointercancel', pusc);
    c.addEventListener('wheel', e => { e.preventDefault(); e.stopPropagation(); if (o.zlapana) o.zlapana();
      let n = e.wheelDeltaY ? -e.wheelDeltaY / 120 : Math.sign(e.deltaY); if (Math.abs(n) > 0.7) n = Math.round(n);
      r.kolko(n, performance.now()); }, { passive: false });
    r.klatka = teraz => {             // wołana co klatkę; zwraca true, gdy czas sam płynie
      const dt = Math.min((teraz - (t || teraz)) / 1000, 0.1); t = teraz;      // po uśpionej karcie nie przeskakuj
      const d = r.krok(dt); if (d) o.przesun(d); return !!(r.film || r.predkosc || r.zapas);
    };
    r.rysuj = () => {
      const D = devicePixelRatio, W = c.clientWidth, H = c.clientHeight, x = c.getContext('2d'), T = o.czas(); if (!W || !H) return;
      if (c.width !== Math.round(W * D) || c.height !== Math.round(H * D)) { c.width = Math.round(W * D); c.height = Math.round(H * D); }
      x.setTransform(D, 0, 0, D, 0, 0);
      const POL = GODZINA / 2, i0 = Math.floor((T - H / 2 / px) / POL), i1 = Math.ceil((T + H / 2 / px) / POL), gdzie = m => H / 2 + (m - T) * px;
      for (let i = i0; i < i1; i++) { const a = gdzie(i * POL), s = x.createLinearGradient(0, a, 0, a + PX / 2); s.addColorStop(0, o.barwa(o.slonce(i * POL))); s.addColorStop(1, o.barwa(o.slonce((i + 1) * POL))); x.fillStyle = s; x.fillRect(0, a, W, PX / 2 + 1); }
      x.textBaseline = 'middle'; x.textAlign = 'right'; x.fillStyle = x.strokeStyle = '#fff'; x.shadowColor = '#000'; x.shadowBlur = 3;
      for (let i = i0; i <= i1; i++) {
        const a = Math.round(gdzie(i * POL)) + 0.5, d = new Date(i * POL), h = d.getHours(), pelna = d.getMinutes() === 0;
        x.globalAlpha = pelna ? 0.9 : 0.45; x.lineWidth = 1; x.beginPath(); x.moveTo(0, a); x.lineTo(pelna ? 14 : 7, a); x.stroke();
        if (!pelna || Math.abs(a - H / 2) < 9) continue;      // tę godzinę przekreślałaby kreska, a stoi dużymi cyframi nad taśmą
        x.font = h ? '14px sans-serif' : 'bold 14px sans-serif'; x.fillText(h ? h + ':00' : d.getDate() + '.' + String(d.getMonth() + 1).padStart(2, '0'), W - 8, a);
      }
      x.globalAlpha = 1; x.fillStyle = '#ff2a1f'; x.fillRect(0, H / 2 - 1.5, W, 3); x.beginPath(); x.moveTo(0, H / 2 - 8); x.lineTo(11, H / 2); x.lineTo(0, H / 2 + 8); x.fill(); x.shadowBlur = 0;
    };
    return r;
  }
  g.Tasma = { ruch, tasma, GODZINA };
  if (typeof module !== 'undefined') module.exports = g.Tasma;
})(typeof window !== 'undefined' ? window : globalThis);
