// Версия резюме для печати: кнопка открывает системный диалог печати (там же «Сохранить как PDF»).
const button = document.querySelector('[data-print]');
if (button) {
  button.hidden = false;
  button.addEventListener('click', () => window.print());
}
