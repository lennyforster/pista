(() => {
  const visor = document.querySelector('dialog');
  if (!visor || !visor.showModal) return;
  const img = visor.querySelector('img'), cuenta = visor.querySelector('.cuenta');
  let fotos = [], i = 0, desde = null;
  const ver = n => {
    i = (n + fotos.length) % fotos.length;
    const mini = fotos[i].querySelector('img');
    img.removeAttribute('srcset'); img.src = mini.currentSrc || mini.src; img.alt = mini.alt;
    if (mini.srcset) { img.sizes = '100vw'; img.srcset = mini.srcset; }
    visor.classList.toggle('redondo', !!fotos[i].closest('.redonda')); cuenta.textContent = `#${i + 1} de ${fotos.length}`;
    [1, -1].forEach(d => { const v = fotos[(i + d + fotos.length) % fotos.length].querySelector('img'); if (v.srcset) { const p = new Image(); p.sizes = '100vw'; p.srcset = v.srcset; } });
  };
  document.addEventListener('click', e => {
    const f = e.target.closest('.foto'); if (!f) return;
    fotos = [...f.closest('main').querySelectorAll('.foto')]; ver(fotos.indexOf(f)); visor.showModal();
  });
  visor.querySelector('.anterior').onclick = () => ver(i - 1);
  visor.querySelector('.siguiente').onclick = () => ver(i + 1);
  visor.querySelector('.cerrar').onclick = () => visor.close();
  img.onclick = () => visor.close();
  visor.addEventListener('keydown', e => { if (e.key === 'ArrowRight') ver(i + 1); if (e.key === 'ArrowLeft') ver(i - 1); });
  visor.addEventListener('touchstart', e => { desde = e.touches.length === 1 ? e.touches[0].clientX : null; }, { passive: true });
  visor.addEventListener('touchend', e => {
    if (desde === null) return;
    const d = e.changedTouches[0].clientX - desde; desde = null;
    if (Math.abs(d) > 40) { e.preventDefault(); ver(i + (d < 0 ? 1 : -1)); }
  });
})();
