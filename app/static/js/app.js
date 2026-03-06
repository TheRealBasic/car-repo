document.querySelectorAll('.card-animate,.glass,.hero-panel').forEach((el, idx) => {
  gsap.from(el, {opacity: 0, y: 28, duration: 0.5, delay: idx * 0.04, ease: 'power2.out'});
});
window.addEventListener('scroll', () => {
  const y = window.scrollY;
  document.querySelectorAll('.hero-panel').forEach(panel => {
    panel.style.transform = `translateY(${Math.min(y * 0.06, 18)}px) scale(${1 - Math.min(y * 0.00015, 0.04)})`;
    panel.style.filter = `blur(${Math.min(y * 0.01, 1.8)}px)`;
  });
});
