const menuToggle = document.querySelector('#menuToggle');
const sidebar = document.querySelector('#sidebar');
menuToggle?.addEventListener('click', () => sidebar?.classList.toggle('open'));
document.querySelectorAll('.flash-close').forEach((button) => {
  button.addEventListener('click', () => button.closest('.flash')?.remove());
});
document.querySelectorAll('[data-timer]').forEach((timer) => {
  let remaining = Number(timer.dataset.timer) || 600;
  const form = timer.closest('form');
  const update = () => {
    const minutes = Math.floor(remaining / 60).toString().padStart(2, '0');
    const seconds = (remaining % 60).toString().padStart(2, '0');
    timer.textContent = `${minutes}:${seconds}`;
    if (remaining <= 0) {
      form?.requestSubmit();
      return;
    }
    remaining -= 1;
    window.setTimeout(update, 1000);
  };
  update();
});
