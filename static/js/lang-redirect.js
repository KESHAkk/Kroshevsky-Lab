// Корень сайта: отправляет на язык, выбранный в прошлый раз, иначе на язык браузера, иначе на язык по умолчанию.
(function () {
  var script = document.currentScript;
  var langs = script.getAttribute('data-langs').split(' ');
  var target = script.getAttribute('data-default');
  var saved = null;
  try {
    saved = localStorage.getItem('lang');
  } catch (e) {
    try { saved = JSON.parse(window.name).lab.lang; } catch (e2) { /* выбора нет */ }
  }
  var wanted = typeof saved === 'string' && saved ? saved : (navigator.language || '').slice(0, 2).toLowerCase();
  if (langs.indexOf(wanted) !== -1) target = wanted;
  location.replace(target + '/' + (script.getAttribute('data-index') || ''));
})();
