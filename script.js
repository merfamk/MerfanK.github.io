(function () {
  'use strict';

  var $ = function (id) { return document.getElementById(id); };

  // Footer year
  $('year').textContent = new Date().getFullYear();

  var compact = new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 });
  var full = new Intl.NumberFormat('en');

  function showCount(statId, numId, value) {
    if (typeof value !== 'number' || !isFinite(value)) return;
    var num = $(numId);
    num.textContent = compact.format(value);
    num.title = full.format(value);
    $(statId).hidden = false;
  }

  function timeAgo(iso) {
    var t = new Date(iso).getTime();
    if (!t) return '';
    var diff = (t - Date.now()) / 1000;
    var rtf = new Intl.RelativeTimeFormat('en', { numeric: 'auto' });
    var units = [
      ['year', 31536000], ['month', 2592000], ['week', 604800],
      ['day', 86400], ['hour', 3600], ['minute', 60]
    ];
    for (var i = 0; i < units.length; i++) {
      if (Math.abs(diff) >= units[i][1]) {
        return rtf.format(Math.round(diff / units[i][1]), units[i][0]);
      }
    }
    return 'just now';
  }

  function render(data) {
    var tg = data.telegram || {};
    var yt = data.youtube || {};

    showCount('tg-stat', 'tg-subs', tg.subscribers);
    showCount('yt-stat', 'yt-subs', yt.subscribers);

    var v = yt.latest_video;
    if (v && v.id) {
      var link = $('yt-video');
      link.href = 'https://www.youtube.com/watch?v=' + encodeURIComponent(v.id);
      $('yt-thumb').src = v.thumbnail || ('https://i.ytimg.com/vi/' + encodeURIComponent(v.id) + '/hqdefault.jpg');
      $('yt-title').textContent = v.title || '';
      $('yt-date').textContent = v.published ? 'Posted ' + timeAgo(v.published) : '';
      link.hidden = false;
    }
  }

  // stats.json is refreshed by the GitHub Action. If it is missing or empty,
  // the page simply shows the channel buttons without numbers.
  fetch('data/stats.json', { cache: 'no-cache' })
    .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(render)
    .catch(function () { /* keep the plain layout */ });
})();
