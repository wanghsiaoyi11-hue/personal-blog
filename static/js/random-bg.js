// 随机背景的图源（实际启用哪些由下面的 ENABLED_SOURCES 决定）：
//   lolicon —— 服务端 /api/background/ 代取 api.lolicon.app 的图（浏览器直连带 Origin 会被 403）
//   dmoe    —— 浏览器直接取 https://www.dmoe.cc/random.php 的 JPEG（目前隔离，不参与）
// 只接受 16:9（约 1920x1080）的图：比例不对就当作没拿到。
//
// 加载策略（让慢图、死图不挡路，也不怕连点）：
//   1) 失败快判：接口出错 / 图片 onerror / 比例不对 → 立刻判失败，马上抽下一张；
//   2) 抢答：一张图 HEDGE_AFTER 毫秒还没好，就并行再抽一张，谁先成功显示谁，其余取消；
//   3) 一轮最多 MAX_ATTEMPTS 张，都失败就保留当前背景（首次失败则是纯暖色底）；
//   4) 加载中再点「换一张背景」= 取消这一轮、重新抽；连点按 CLICK_DEBOUNCE 防抖合并成一次；
//      每一轮有独立的 runId，旧一轮迟到的结果一律丢弃，不会把新图盖掉。
(function () {
  var layer = document.getElementById('bgPhoto');
  var shuffle = document.getElementById('bgShuffle');
  if (!layer) return;

  var HEDGE_AFTER = 3500;    // 超过这么久还没好，就并行再抽一张
  var MAX_ATTEMPTS = 3;      // 一轮加载最多抽几张
  var PICK_TIMEOUT = 6000;   // 等服务端给地址最多等这么久
  var IMAGE_TIMEOUT = 15000; // 单张图最多等这么久
  var CLICK_DEBOUNCE = 250;  // 连点合并窗口
  var API = '/api/background/';
  var DMOE = 'https://www.dmoe.cc/random.php';

  var sources = [
    {
      name: 'lolicon',
      pick: function (signal) {
        return fetch(API + '?t=' + Date.now(), { headers: { Accept: 'application/json' }, signal: signal })
          .then(function (res) {
            if (!res.ok) {
              var err = new Error('lolicon http ' + res.status);
              err.fatal = (res.status === 429);   // 被限流就别再重试，越试越糟
              throw err;
            }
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

  // 16:9 的目标比例与容差：1920x1080、2048x1152、1280x720 都落在容差内。
  var TARGET_RATIO = 16 / 9;
  var RATIO_TOLERANCE = 0.015;

  var cursor = 0;
  var runId = 0;          // 当前轮次代号：只有这一轮的结果才允许上屏
  var liveImages = [];    // 本轮还在加载的 Image（取消时 abort）
  var liveTimers = [];    // 本轮还在计时的定时器
  var clickTimer = null;

  function timer(fn, ms) {
    var id = window.setTimeout(fn, ms);
    liveTimers.push(id);
    return id;
  }

  function dropTimer(id) {
    window.clearTimeout(id);
    var at = liveTimers.indexOf(id);
    if (at !== -1) liveTimers.splice(at, 1);
  }

  function cancelRun() {
    liveImages.forEach(function (img) {
      img.onload = img.onerror = null;
      img.src = '';
    });
    liveTimers.forEach(window.clearTimeout);
    liveImages = [];
    liveTimers = [];
  }

  // 站内跳页（首页 / 项目 / 文章 …）沿用同一张背景，不再重新请求；F5 刷新或首次打开才换新的。
  var STORE_KEY = 'bg-photo';

  function readStored() {
    try {
      var raw = window.sessionStorage.getItem(STORE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (e) { return null; }
  }

  function remember(src) {
    try { window.sessionStorage.setItem(STORE_KEY, JSON.stringify({ url: src })); } catch (e) {}
  }

  function apply(src) {
    layer.style.backgroundImage = 'url("' + src + '")';
    layer.classList.add('is-ready');
  }

  function setLoading(state) {
    if (!shuffle) return;
    shuffle.hidden = false;
    shuffle.classList.toggle('is-loading', state);
    shuffle.setAttribute('aria-busy', state ? 'true' : 'false');
  }

  // 抽一次：向图源要地址并预加载；接口出错、图片 onerror、超时、比例不对都会 reject。
  function drawOnce(source) {
    return new Promise(function (resolve, reject) {
      var controller = typeof AbortController === 'function' ? new AbortController() : null;
      var pickTimer = timer(function () {
        if (controller) controller.abort();
        reject(new Error('pick timeout'));
      }, PICK_TIMEOUT);

      source.pick(controller ? controller.signal : undefined).then(function (url) {
        dropTimer(pickTimer);

        var probe = new Image();
        probe.decoding = 'async';
        liveImages.push(probe);

        var imgTimer = timer(function () {
          probe.onload = probe.onerror = null;
          probe.src = '';
          reject(new Error('image timeout'));
        }, IMAGE_TIMEOUT);

        probe.onload = function () {
          dropTimer(imgTimer);
          var ratio = probe.naturalHeight ? probe.naturalWidth / probe.naturalHeight : 0;
          if (Math.abs(ratio - TARGET_RATIO) > RATIO_TOLERANCE) {
            reject(new Error('ratio ' + ratio.toFixed(3) + ' is not 16:9'));
            return;
          }
          resolve(probe.src);
        };
        probe.onerror = function () {
          dropTimer(imgTimer);
          reject(new Error('image failed'));
        };
        probe.src = url;
      }, function (err) {
        dropTimer(pickTimer);
        reject(err);
      });
    });
  }

  function start() {
    runId += 1;
    var myRun = runId;
    cancelRun();
    setLoading(true);

    var launched = 0;   // 本轮已发起的尝试数
    var failed = 0;     // 本轮已失败的尝试数
    var finished = false;

    function launch() {
      if (myRun !== runId || finished || launched >= MAX_ATTEMPTS) return;
      launched += 1;
      var source = active[cursor % active.length];
      cursor += 1;

      drawOnce(source).then(function (src) {
        if (myRun !== runId || finished) return;
        finished = true;
        cancelRun();
        apply(src);
        remember(src);
        setLoading(false);
      }, function (err) {
        if (myRun !== runId || finished) return;
        if (err && err.fatal) {          // 上游限流（429）：这一轮到此为止，保留当前背景
          finished = true;
          cancelRun();
          setLoading(false);
          return;
        }
        failed += 1;
        if (failed < launched) return;      // 还有并行的没出结果，等它
        if (launched < MAX_ATTEMPTS) {
          launch();                         // 已发起的都失败了 → 立刻再抽一张
        } else {
          finished = true;                  // 抽满都失败：保持现状
          cancelRun();
          setLoading(false);
        }
      });

      // 抢答：到点还没成功，就并行再抽一张（受 MAX_ATTEMPTS 限制）
      timer(function () {
        if (myRun === runId && !finished) launch();
      }, HEDGE_AFTER);
    }

    launch();
  }

  if (shuffle) {
    shuffle.addEventListener('click', function () {
      if (clickTimer) window.clearTimeout(clickTimer);
      clickTimer = window.setTimeout(function () {
        clickTimer = null;
        start();
      }, CLICK_DEBOUNCE);
    });
  }

  // 判断这次是「刷新」还是「站内跳页 / 前进后退」：只有刷新（或没有存图）才重新抽。
  var navType = 'navigate';
  try {
    var entries = window.performance.getEntriesByType('navigation');
    if (entries && entries.length) navType = entries[0].type;
  } catch (e) {}

  var stored = readStored();
  if (stored && stored.url && navType !== 'reload') {
    apply(stored.url);
    setLoading(false);   // 复用旧图时也要把「换一张背景」按钮露出来
  } else {
    start();
  }
})();
