/* 모닝 레이더 — 공고 전체(/gonggo/) 검색·조건 고르기.
   서버에서 만든 표를 그대로 두고, 조건에 맞지 않는 줄만 숨긴다.
   남은 날(D-day)은 보는 날짜 기준으로 다시 계산하고, 마감일이 지난 공고는 숨긴다. */
(function () {
  var root = document.querySelector('article.gonggo');
  if (!root) return;

  var q = document.getElementById('gq');
  var selG = document.getElementById('gg');
  var selF = document.getElementById('gf');
  var selD = document.getElementById('gd');
  var chkN = document.getElementById('gn');
  var stat = document.getElementById('gstat');
  var groups = Array.prototype.slice.call(root.querySelectorAll('details.ggrp'));
  var urgent = document.getElementById('g-urgent');

  function iso(d) {
    return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
  }
  function days(a, b) { // b - a (일)
    return Math.round((Date.parse(b + 'T00:00:00Z') - Date.parse(a + 'T00:00:00Z')) / 86400000);
  }
  // 한국 시간 기준 오늘
  var now = new Date(Date.now() + (new Date().getTimezoneOffset() + 540) * 60000);
  var today = iso(now);
  var since = iso(new Date(now.getTime() - 7 * 86400000));

  var rows = Array.prototype.slice.call(root.querySelectorAll('table.gtab tbody tr')).map(function (tr) {
    var end = tr.getAttribute('data-end') || '';
    var left = end ? days(today, end) : null;
    if (end) {
      var cell = tr.querySelector('.dday');
      if (cell) cell.textContent = left === 0 ? 'D-DAY' : (left > 0 ? 'D-' + left : '마감');
    }
    return {
      tr: tr,
      text: tr.textContent.toLowerCase(),
      end: end,
      left: left,
      closed: left !== null && left < 0,
      reg: tr.getAttribute('data-reg') || '',
      f: tr.getAttribute('data-f') || '',
      g: tr.getAttribute('data-g') || '',
      o: tr.getAttribute('data-o') || '',
      urgent: !!(urgent && urgent.contains(tr))
    };
  });

  function apply() {
    var words = (q.value || '').toLowerCase().split(/\s+/).filter(Boolean);
    var g = selG.value, f = selF.value, d = selD.value, n = chkN.checked;
    var active = !!(words.length || g || f || d || n);
    var shown = 0;

    rows.forEach(function (r) {
      var ok = !r.closed;
      if (ok && r.urgent && (r.left === null || r.left > 7)) ok = false;
      if (ok && g) ok = g.charAt(0) === 'g' ? r.g === g.slice(2) : r.o === g.slice(2);
      if (ok && f) ok = r.f === f;
      if (ok && d === '7') ok = r.left !== null && r.left <= 7;
      if (ok && d === '30') ok = r.left !== null && r.left <= 30;
      if (ok && d === 'dated') ok = r.left !== null;
      if (ok && d === 'open') ok = r.left === null;
      if (ok && n) ok = r.reg >= since;
      if (ok) for (var i = 0; i < words.length; i++) { if (r.text.indexOf(words[i]) < 0) { ok = false; break; } }
      r.tr.hidden = !ok;
      if (ok && !r.urgent) shown++;
    });

    groups.forEach(function (grp) {
      var visible = grp.querySelectorAll('tbody tr:not([hidden])').length;
      var cnt = grp.querySelector('.gcnt');
      if (cnt) cnt.textContent = visible;
      grp.hidden = visible === 0;
      if (grp !== urgent) {
        if (active) { if (!grp.hasAttribute('data-was')) grp.setAttribute('data-was', grp.open ? '1' : '0'); grp.open = visible > 0 && visible <= 200; }
        else if (grp.hasAttribute('data-was')) { grp.open = grp.getAttribute('data-was') === '1'; grp.removeAttribute('data-was'); }
      }
    });
    Array.prototype.forEach.call(root.querySelectorAll('section'), function (sec) {
      var gs = sec.querySelectorAll('details.ggrp');
      if (!gs.length) return;
      var any = false;
      Array.prototype.forEach.call(gs, function (x) { if (!x.hidden) any = true; });
      sec.hidden = !any;
    });
    Array.prototype.forEach.call(root.querySelectorAll('.gchips'), function (p) { p.hidden = active; });

    if (stat) {
      stat.textContent = active
        ? '조건에 맞는 공고 ' + shown.toLocaleString('ko-KR') + '건입니다.' + (shown === 0 ? ' 검색어나 조건을 줄여 보십시오.' : '')
        : '소관 이름을 누르면 목록이 펼쳐집니다. 검색하거나 조건을 고르면 맞는 공고만 보입니다.';
    }
    if (active && typeof window.gtag === 'function') {
      clearTimeout(apply.t);
      apply.t = setTimeout(function () {
        window.gtag('event', 'gonggo_filter', { search_term: words.join(' ').slice(0, 60), filter_org: g.slice(2), filter_field: f, filter_due: d, result_count: shown });
      }, 1500);
    }
  }

  // 위쪽 소관 이름을 누르면 해당 묶음을 펼친다
  root.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('.gchips a') : null;
    if (!a) return;
    var el = document.getElementById((a.getAttribute('href') || '').slice(1));
    if (el && el.tagName === 'DETAILS') el.open = true;
  });
  if (location.hash) {
    var el = document.getElementById(location.hash.slice(1));
    if (el && el.tagName === 'DETAILS') el.open = true;
  }

  [q, selG, selF, selD, chkN].forEach(function (c) {
    c.addEventListener(c === q ? 'input' : 'change', apply);
  });
  // ?q=검색어 로 들어오면 바로 검색
  var m = location.search.match(/[?&]q=([^&]+)/);
  if (m) { try { q.value = decodeURIComponent(m[1].replace(/\+/g, ' ')); } catch (e) { /* 무시 */ } }
  apply();
})();
