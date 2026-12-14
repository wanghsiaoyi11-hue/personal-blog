// 随机背景：每次打开每页换一张（dmoe.cc 的随机二次元图接口）。
// 图约 0.5–1MB、3–4 秒才到，所以先隐藏、加载完再淡入；失败就保持纯暖色底。
(function () {
  var layer = document.getElementById('bgPhoto');
  var shuffle = document.getElementById('bgShuffle');
  if (!layer) return;

  var ENDPOINT = 'https://www.dmoe.cc/random.php';
  var TIMEOUT = 15000;
  var busy = false;
  var timer = null;

  function setBusy(state) {
    busy = state;
    if (shuffle) shuffle.disabled = state;
    if (shuffle) shuffle.hidden = false;
  }

  function load() {
    if (busy) return;
    setBusy(true);

    var probe = new Image();
    probe.decoding = 'async';

    timer = window.setTimeout(function () {
      timer = null;
      probe.onload = probe.onerror = null;
      probe.src = '';
      setBusy(false);
    }, TIMEOUT);

    probe.onload = function () {
      if (timer) { window.clearTimeout(timer); timer = null; }
      layer.style.backgroundImage = 'url("' + probe.src + '")';
      layer.classList.add('is-ready');
      setBusy(false);
    };

    probe.onerror = function () {
      if (timer) { window.clearTimeout(timer); timer = null; }
      setBusy(false);
    };

    probe.src = ENDPOINT + '?t=' + Date.now();
  }

  load();
  if (shuffle) shuffle.addEventListener('click', load);
})();
