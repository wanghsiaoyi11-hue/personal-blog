// 随机背景的图源（实际启用哪些由下面的 ENABLED_SOURCES 决定）：
//   lolicon —— 服务端 /api/background/ 代取 api.lolicon.app 的图（浏览器直连带 Origin 会被 403）
//   dmoe    —— 浏览器直接取 https://www.dmoe.cc/random.php 的 JPEG（目前隔离，不参与）
// 只接受 16:9（约 1920x1080）的图：比例不对就当作没拿到。
// 拿不到时用下一个启用的源再试一次；都失败就保留当前背景（第一次就失败则保持纯暖色底），按钮始终会恢复可点。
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

  // 图源开关：现在只用 lolicon，dmoe 先隔离（代码保留，不参与轮换）。
  // 想恢复双源轮换，把这里改成 ['lolicon', 'dmoe'] 即可。
  var ENABLED_SOURCES = ['lolicon'];
  var active = sources.filter(function (s) { return ENABLED_SOURCES.indexOf(s.name) !== -1; });
  if (!active.length) return;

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

  // 16:9 的目标比例与容差：1920x1080、2048x1152、1280x720 都落在容差内。
  var TARGET_RATIO = 16 / 9;
  var RATIO_TOLERANCE = 0.015;

  function preload(src) {
    return new Promise(function (resolve, reject) {
      var probe = new Image();
      probe.decoding = 'async';
      probe.onload = function () {
        var ratio = probe.naturalHeight ? probe.naturalWidth / probe.naturalHeight : 0;
        if (Math.abs(ratio - TARGET_RATIO) > RATIO_TOLERANCE) {
          reject(new Error('ratio ' + ratio.toFixed(3) + ' is not 16:9'));
          return;
        }
        resolve(probe.src);
      };
      probe.onerror = function () { reject(new Error('image failed')); };
      probe.src = src;
    });
  }

  function attempt(index) {
    var source = active[index % active.length];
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
      .catch(function () { /* 两次都没拿到（图挂了或比例不对）：保持现状 */ })
      .then(function () { setBusy(false); });
  }

  load();
  if (shuffle) shuffle.addEventListener('click', load);
})();
