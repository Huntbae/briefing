/* 모닝 레이더 방문 통계 — 기사 단위 표식.
   Google 애널리틱스 4에 아래 이벤트를 보낸다. 개인을 알아볼 수 있는 값은 보내지 않는다.
     article_view     기사(또는 공고 레이더·체크리스트)의 40% 이상이 2초 넘게 화면에 머묾
     more_open        "더보기 · 파급효과 분석"을 펼침
     source_click     출처·공고 원문 링크를 누름
     subscribe_click  구독 신청·구독 안내 링크를 누름
   공통 값: issue_date(호 날짜), section_id(코너), article_id(기사 번호), article_title(기사 제목) */
(function () {
  if (typeof window.gtag !== 'function') return;

  var art = document.querySelector('article.issue');
  var m = location.pathname.match(/^\/(\d{4})\/(\d{2})\/(\d{2})\//);
  var issueDate = m ? m[1] + '-' + m[2] + '-' + m[3] : (art && art.getAttribute('data-date')) || '';

  function info(el) {
    var item = el.closest('.item');
    var sec = el.closest('section[id]');
    var h = item ? item.querySelector('h3') : null;
    return {
      issue_date: issueDate,
      section_id: sec ? sec.id : '',
      article_id: item ? item.id : (sec ? sec.id : ''),
      article_title: h ? h.textContent.trim().slice(0, 100) : ''
    };
  }

  function send(name, el, extra) {
    var p = info(el);
    if (extra) for (var k in extra) p[k] = extra[k];
    window.gtag('event', name, p);
  }

  // 더보기 펼침
  Array.prototype.forEach.call(document.querySelectorAll('details.impact'), function (d) {
    d.addEventListener('toggle', function () { if (d.open) send('more_open', d); });
  });

  // 기사 읽음: 한 페이지에서 기사마다 한 번만
  if ('IntersectionObserver' in window) {
    var timers = new Map();
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        var el = en.target;
        if (en.isIntersecting) {
          if (timers.has(el)) return;
          timers.set(el, setTimeout(function () {
            io.unobserve(el);
            timers.delete(el);
            send('article_view', el);
          }, 2000));
        } else if (timers.has(el)) {
          clearTimeout(timers.get(el));
          timers.delete(el);
        }
      });
    }, { threshold: 0.4 });
    Array.prototype.forEach.call(document.querySelectorAll('.item, #radar, #checklist'), function (el) { io.observe(el); });
  }

  // 출처·공고 링크, 구독 링크
  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('a[href]') : null;
    if (!a) return;
    var href = a.getAttribute('href') || '';
    if (a.closest('.cta') || /^\/subscribe\//.test(href) || (/^mailto:/.test(href) && /구독/.test(href))) {
      send('subscribe_click', a);
    } else if (a.closest('.src') || a.closest('table.radar')) {
      send('source_click', a, { link_url: a.href.slice(0, 200) });
    }
  });
})();
