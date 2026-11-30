// Ставит выбранную тему до первой отрисовки, чтобы страница не мигала.
// Это обычный (не module) скрипт в <head>: он выполняется раньше, чем браузер нарисует страницу.
(function () {
  var theme = null;
  try {
    theme = localStorage.getItem('theme');
  } catch (e) {
    // хранилище недоступно: выбор лежит в window.name (см. store.js)
    try { theme = JSON.parse(window.name).lab.theme; } catch (e2) { /* выбора нет: остаётся системная тема */ }
  }
  if (theme === 'light' || theme === 'dark') document.documentElement.setAttribute('data-theme', theme);
})();
