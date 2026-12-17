(() => {
  const celu = matchMedia('(max-width:767px)');
  const raiz = document.documentElement;
  if ('IntersectionObserver' in window) {
    raiz.classList.add('js');
    const ojo = new IntersectionObserver(es => es.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add('visto'); ojo.unobserve(e.target); }
    }), { rootMargin: '40px 0px 0px' });
    document.querySelectorAll('.sube').forEach(x => ojo.observe(x));
  }
  const visor = document.querySelector('dialog');
  if (!visor || !visor.showModal) return;
  const img = visor.querySelector('img');
  let fotos = [], i = 0, desde = null;
  const ver = n => {
    i = (n + fotos.length) % fotos.length;
    const mini = fotos[i].querySelector('img');
    img.removeAttribute('srcset'); img.src = mini.currentSrc || mini.src;
    img.alt = mini.alt; img.sizes = '100vw'; img.srcset = mini.srcset;
    [1, -1].forEach(d => { const v = fotos[(i + d + fotos.length) % fotos.length].querySelector('img'); const p = new Image(); p.sizes = '100vw'; p.srcset = v.srcset; });
  };
  document.addEventListener('click', e => {
    const f = e.target.closest('.foto');
    if (!f || e.metaKey || e.ctrlKey || e.shiftKey) return;
    if (f.tagName === 'A' && celu.matches) return;
    e.preventDefault();
    fotos = [...f.closest('main').querySelectorAll('.foto')].filter(x => x.offsetParent);
    ver(fotos.indexOf(f)); visor.showModal();
  });
  visor.querySelector('.anterior').onclick = () => ver(i - 1);
  visor.querySelector('.siguiente').onclick = () => ver(i + 1);
  visor.querySelector('.cerrar').onclick = () => visor.close();
  visor.addEventListener('click', e => { if (e.target === visor || e.target === img) visor.close(); });
  visor.addEventListener('keydown', e => { if (e.key === 'ArrowRight') ver(i + 1); if (e.key === 'ArrowLeft') ver(i - 1); });
  visor.addEventListener('touchstart', e => { desde = e.touches.length === 1 ? e.touches[0].clientX : null; }, { passive: true });
  visor.addEventListener('touchend', e => {
    if (desde === null) return;
    const d = e.changedTouches[0].clientX - desde; desde = null;
    if (Math.abs(d) > 40) { e.preventDefault(); ver(i + (d < 0 ? 1 : -1)); }
  });
})();
