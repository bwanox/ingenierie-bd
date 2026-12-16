/**
 * Smooth navigation: cross-document View Transitions are declared in CSS
 * (@view-transition { navigation: auto }) — browsers that support it animate
 * page changes natively; others just navigate. Here we only prefetch internal
 * pages on hover/focus so the transition feels instant.
 */
(function () {
  'use strict';
  var seen = {};
  function prefetch(href) {
    if (!href || seen[href]) return;
    seen[href] = true;
    var link = document.createElement('link');
    link.rel = 'prefetch';
    link.href = href;
    document.head.appendChild(link);
  }
  function internalHtml(a) {
    var href = a.getAttribute('href') || '';
    if (!href || href.charAt(0) === '#' || /^(https?:)?\/\//.test(href) || href.indexOf('mailto:') === 0) return null;
    var clean = href.split('#')[0];
    return clean && /\.html?$/.test(clean) ? clean : null;
  }
  document.addEventListener('pointerenter', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (a) prefetch(internalHtml(a));
  }, true);
  document.addEventListener('focusin', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (a) prefetch(internalHtml(a));
  });
})();
