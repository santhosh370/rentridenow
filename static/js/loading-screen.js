(function () {
  var loader = document.getElementById('rrn-loading-screen');
  var image = loader && loader.querySelector('img');

  if (!loader || !image || document.documentElement.classList.contains('rrn-skip-loader')) {
    return;
  }

  var imageLoadedAt = 0;
  var pageLoaded = document.readyState === 'complete';
  var dismissed = false;
  var minimumDisplayTimer;
  var fallbackTimer = window.setTimeout(dismiss, 12000);

  function dismiss() {
    if (dismissed) return;
    dismissed = true;
    window.clearTimeout(fallbackTimer);
    window.clearTimeout(minimumDisplayTimer);
    loader.classList.add('rrn-loader--dismissed');
    window.setTimeout(function () {
      loader.remove();
    }, 500);
  }

  function tryDismiss() {
    if (dismissed || !pageLoaded || !imageLoadedAt) return;
    var remaining = Math.max(0, 2200 - (Date.now() - imageLoadedAt));
    window.clearTimeout(minimumDisplayTimer);
    minimumDisplayTimer = window.setTimeout(dismiss, remaining);
  }

  function onImageLoad() {
    if (image.naturalWidth === 0) {
      dismiss();
      return;
    }
    imageLoadedAt = Date.now();
    tryDismiss();
  }

  image.addEventListener('load', onImageLoad, { once: true });
  image.addEventListener('error', dismiss, { once: true });
  if (image.complete) {
    onImageLoad();
  }

  if (!pageLoaded) {
    window.addEventListener('load', function () {
      pageLoaded = true;
      tryDismiss();
    }, { once: true });
  }
})();
