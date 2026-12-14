// 色调切换：四套变量写在 style.css 的 :root / [data-theme]，这里只管选择与记忆。
(function () {
  var root = document.documentElement;
  var chips = Array.prototype.slice.call(document.querySelectorAll('[data-theme-set]'));
  var KEY = 'site-theme';
  if (!chips.length) return;

  function paint(name) {
    if (name === 'warm') {
      root.removeAttribute('data-theme');
    } else {
      root.setAttribute('data-theme', name);
    }
    chips.forEach(function (chip) {
      chip.setAttribute('aria-pressed', String(chip.dataset.themeSet === name));
    });
  }

  paint(root.getAttribute('data-theme') || 'warm');

  chips.forEach(function (chip) {
    chip.addEventListener('click', function () {
      paint(chip.dataset.themeSet);
      try { localStorage.setItem(KEY, chip.dataset.themeSet); } catch (e) {}
    });
  });
})();
