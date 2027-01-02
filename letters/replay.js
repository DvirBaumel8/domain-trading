// Draws a visit over our own page (journey.py): the way of the mouse, the clicks in order, and what was on the screen. Only for whoever has the password of /stats.
(() => {
  const NS = 'http://www.w3.org/2000/svg';
  const add = (to, tag, attrs, text) => { const el = document.createElementNS(NS, tag); for (const k in attrs) el.setAttribute(k, attrs[k]); if (text) el.textContent = text; to.append(el); return el; };
  for (const stage of document.querySelectorAll('[data-replay]')) {
    const d = JSON.parse(stage.dataset.replay), inner = document.createElement('div'), one = d.map ? null : d.trails[0];
    const size = Math.min(1, stage.clientWidth / d.width);
    inner.className = 'in';
    Object.assign(inner.style, { width: `${d.width}px`, height: `${d.height}px`, transform: `scale(${size})`, marginBottom: `${d.height * (size - 1)}px` });
    if (d.page) { const f = document.createElement('iframe'); Object.assign(f, { src: d.page, width: d.width, height: d.height, tabIndex: -1, title: 'page' }); inner.append(f); }
    const svg = add(inner, 'svg', { viewBox: `0 0 ${d.width} ${d.height}` });
    stage.append(inner);
    const px = (s) => [s[2] / 1000 * d.width, s[3]];
    const draw = (until) => {
      svg.replaceChildren();
      let n = 0;
      for (const trail of d.trails) {
        const done = trail.filter((s) => s[0] <= until), mouse = done.filter((s) => s[1] === 'm' || s[1] === 'k' || s[1] === 'x').map(px);
        if (one && mouse.length > 1) add(svg, 'polyline', { points: mouse.join(' '), fill: 'none', stroke: '#2f6fd0', 'stroke-width': 3, 'stroke-opacity': 0.55, 'stroke-linejoin': 'round' });
        for (const s of done.filter((x) => x[1] === 'k' || x[1] === 'x')) {
          const [x, y] = px(s);
          n += 1;
          add(svg, 'circle', { cx: x, cy: y, r: one ? 17 : 13, fill: s[1] === 'x' ? '#c62828' : '#1b7f4b', 'fill-opacity': one ? 0.9 : 0.4 });
          if (one) add(svg, 'text', { x, y: y + 6, 'text-anchor': 'middle', fill: '#fff', 'font-size': 17, 'font-family': 'sans-serif' }, String(n));
        }
        if (one && until < Infinity) {
          const top = done.filter((s) => s[1] === 's').pop()?.[3] || 0, last = mouse.at(-1);
          add(svg, 'rect', { x: 2, y: top, width: d.width - 4, height: d.window, fill: 'none', stroke: '#ff8d66', 'stroke-width': 4 });
          if (last) add(svg, 'circle', { cx: last[0], cy: last[1], r: 9, fill: '#2f6fd0' });
          stage.scrollTop = (top - 40) * size;
        }
      }
    };
    draw(Infinity);
    const button = document.querySelector(`[data-play="${stage.id}"]`), lines = [...stage.closest('section').querySelectorAll('[data-at]')];
    let timer = 0;
    const stop = () => { clearInterval(timer); timer = 0; button.textContent = 'הפעל'; draw(Infinity); lines.forEach((l) => l.classList.remove('now')); };
    if (button) button.onclick = () => {
      if (timer) return stop();
      // Twice as fast as it was, and a wait of more than two seconds is cut short.
      let step = 0;
      const stops = [0];
      for (const s of one) while (s[0] > stops.at(-1)) stops.push(s[0] - stops.at(-1) > 20 ? s[0] : Math.min(s[0], stops.at(-1) + 2));
      button.textContent = 'עצור';
      timer = setInterval(() => {
        if (step >= stops.length) return stop();
        const at = stops[step++];
        draw(at);
        const now = lines.filter((l) => +l.dataset.at <= at + 5).pop();
        lines.forEach((l) => l.classList.toggle('now', l === now));
        now?.parentElement.scrollTo({ top: now.offsetTop - now.parentElement.offsetTop - 80 });
      }, 100);
    };
  }
})();
