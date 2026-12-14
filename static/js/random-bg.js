// 随机背景：两个图源轮流上阵，每次加载或点「换一张」换到下一个，失败自动换另一个；
//   1) lolicon —— 服务端 /api/background/ 代取 api.lolicon.app 的图（浏览器直连带 Origin 会被 403）
//   2) dmoe    —— 浏览器直接取 https://www.dmoe.cc/random.php 的 JPEG
// 两个都拿不到时保留当前背景（第一次就失败则保持纯暖色底），按钮始终会恢复可点。
(function () {
  var layer = document.getElementById('bgPhoto');
  var shuffle = document.getElementById('bgShuffle');
  if (!layer) return;

  var TIMEOUT = 20000;
  var API = '/api/background/';
  var DMOE = 'https://www.dmoe.cc/random.php';
  var sources = [
    {
      name: 'lolicon',
      pick: function () {
        return fetch(API + '?t=' + Date.now(), { headers: { Accept: 'application/json' } })
          .then(function (res) {
            if (!res.ok) throw new Error('lolicon http ' + res.status);
            return res.json();
          })
          .then(function (data) {
            if (!data || !data.url) throw new Error('lolicon empty');
            return data.url;
          });
      }
    },
    {
      name: 'dmoe',
      pick: function () {
        return Promise.resolve(DMOE + '?t=' + Date.now());
      }
    }
  ];

  var cursor = 0;
  var busy = false;

  function setBusy(state) {
    busy = state;
    if (shuffle) {
      shuffle.disabled = state;
      shuffle.hidden = false;
    }
  }

  function withTimeout(promise, ms) {
    return new Promise(function (resolve, reject) {
      var timer = window.setTimeout(function () { reject(new Error('timeout')); }, ms);
      promise.then(
        function (value) { window.clearTimeout(timer); resolve(value); },
        function (err) { window.clearTimeout(timer); reject(err); }
      );
    });
  }

  function preload(src) {
    return new Promise(function (resolve, reject) {
      var probe = new Image();
      probe.decoding = 'async';
      probe.onload = function () { resolve(probe.src); };
      probe.onerror = function () { reject(new Error('image failed')); };
      probe.src = src;
    });
  }

  function attempt(index) {
    var source = sources[index % sources.length];
    return withTimeout(source.pick().then(preload), TIMEOUT);
  }

  function load() {
    if (busy) return;
    setBusy(true);
    var start = cursor;
    cursor += 1;

    attempt(start)
      .catch(function () { return attempt(start + 1); })
      .then(function (src) {
        if (!src) return;
        layer.style.backgroundImage = 'url("' + src + '")';
        layer.classList.add('is-ready');
      })
      .catch(function () { /* 两个图源都没拿到：保持现状 */ })
      .then(function () { setBusy(false); });
  }

  load();
  if (shuffle) shuffle.addEventListener('click', load);
})();
