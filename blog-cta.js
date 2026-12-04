// Download layer for the blog posts and the two "alternative" landing pages.
// Each page carries its own download buttons as plain HTML, in a row marked
// .fn-btns near the top and another at the end; this file only adjusts them:
//   - leads with the visitor's platform, or sends an iPhone reader to the
//     half they can install from the phone; an Android reader is told the
//     phone side needs an iPhone,
//   - shows what to do next once the Mac installer starts downloading,
//   - keeps a slim download bar on screen between the two rows.
// Loaded after ref.js, which sets window.fnSource.
(function () {
  try {
    var APP = 'https://apps.apple.com/app/id6777330755';
    var force = new URLSearchParams(location.search).get('os');
    var ua = navigator.userAgent, pf = navigator.platform || '';
    var isIOS = force === 'ios' || (!force && (/iPhone|iPad|iPod/.test(pf) || /iPhone|iPad/.test(ua) || (/Mac/.test(pf) && navigator.maxTouchPoints > 1)));
    var isWin = force === 'windows' || (!force && !isIOS && (/Win/.test(pf) || /Windows/.test(ua)));
    var isAndroid = force === 'android' || (!force && /Android/.test(ua));
    var os = isIOS ? 'ios' : isWin ? 'windows' : 'mac';
    var rows = document.querySelectorAll('.fn-btns');
    if (!rows.length) return;

    var handoff = location.origin + location.pathname + '?utm_source=' +
      encodeURIComponent((window.fnSource || 'direct') + '-handoff');

    function share(ev) {
      if (!navigator.share) return; // the mailto: href does the job
      ev.preventDefault();
      navigator.share({ title: document.title, text: 'Open this on the Mac or Windows PC', url: handoff }).catch(function () {});
    }

    function nextSteps(row) {
      var box = row.parentNode.querySelector('.fn-next');
      if (!box) {
        if (!document.getElementById('fn-next-css')) {
          var st = document.createElement('style');
          st.id = 'fn-next-css';
          st.textContent = '.fn-next{background:#0a0a0a;border:1px solid #2a2f3a;border-radius:10px;padding:14px 16px;margin:0 0 12px;' +
            'color:#cfcfcf;font-size:15px;line-height:1.55;text-align:left}.fn-next strong{color:#e8e8e8}.fn-next a{color:#8ab4ff}' +
            '.fn-next ol{font-size:15px;margin:8px 0 8px 20px;padding:0}.fn-next li{margin-bottom:4px}';
          document.head.appendChild(st);
        }
        box = document.createElement('div');
        box.className = 'fn-next';
        box.innerHTML = '<strong>FastNet.pkg is downloading.</strong> Open it to install FastNet Connect, then:' +
          '<ol><li>Install <a href="' + APP + '">ProxyDeck</a> on your iPhone. It is free.</li>' +
          '<li>In ProxyDeck, select <strong>Mac Bridge</strong> and tap <strong>Start Mac Bridge</strong>.</li>' +
          '<li>Connect from FastNet Connect, over USB or nearby Wi-Fi.</li></ol>' +
          '<a href="/#demo">Watch the 84-second setup</a>';
        row.parentNode.insertBefore(box, row.nextSibling);
      }
    }

    rows.forEach(function (row) {
      var site = !!row.querySelector('.button'); // landing pages use the site's own button classes
      var btn = site ? 'button' : 'fn-btn', alt = site ? 'secondary' : 'alt';
      var mac = row.querySelector('[data-download="mac"]');
      var win = row.querySelector('[data-download="windows"]');
      if (os === 'ios') {
        row.innerHTML = '<a class="' + btn + '" href="' + APP + '" data-download="ios-appstore">Get the free iPhone app</a>' +
          '<a class="' + btn + ' ' + alt + '" data-download="handoff" href="mailto:?subject=' + encodeURIComponent('FastNet for my computer') +
          '&body=' + encodeURIComponent('Open this on the Mac or Windows PC: ' + handoff) + '">Send this page to my computer</a>';
        row.lastChild.addEventListener('click', share);
        var fine = row.parentNode.querySelector('.fn-fine');
        if (fine) {
          fine.innerHTML = "You're on the iPhone, so start with the free app, ProxyDeck. The other half, " +
            '<strong>FastNet Connect</strong>, installs on your Mac or Windows PC: free for your first 2 hours ' +
            'connected, then $29 once.';
        }
        return;
      }
      if (isAndroid) {
        // Neither installer runs on an Android phone, and the phone side is an
        // iPhone app. Say so, and leave the one thing that helps someone who
        // also owns an iPhone.
        row.innerHTML = '<a class="' + btn + '" data-download="handoff" href="mailto:?subject=' + encodeURIComponent('FastNet for my computer') +
          '&body=' + encodeURIComponent('Open this on the Mac or Windows PC: ' + handoff) + '">Send this page to my computer</a>';
        row.lastChild.addEventListener('click', share);
        var needs = document.createElement('p');
        needs.style.cssText = 'margin:20px 0 14px;color:#d6dfef;font-size:15px;line-height:1.5';
        row.style.marginTop = '0';
        needs.innerHTML = '<strong>FastNet needs an iPhone.</strong> The phone side is ProxyDeck, an iPhone app; there is no Android version. ' +
          'Have an iPhone as well as a Mac or Windows PC? Send this page to the computer.';
        row.parentNode.insertBefore(needs, row);
        return;
      }
      if (!mac || !win) return;
      // A post written for one platform keeps that platform in front.
      var lead = row.getAttribute('data-lead') || os;
      var first = lead === 'windows' ? win : mac, second = lead === 'windows' ? mac : win;
      row.insertBefore(first, row.firstChild);
      first.classList.remove(alt);
      second.classList.add(alt);
      first.textContent = (lead === 'windows' ? 'Download for Windows' : 'Download for Mac') + ' — free';
      second.textContent = lead === 'windows' ? 'Download for Mac' : 'Download for Windows';
      mac.addEventListener('click', function () { nextSteps(row); });
    });

    // The bar. Shown once the answer box has scrolled away, hidden again while
    // the closing box is on screen, and gone for the visit once closed.
    var top = document.querySelector('.fn-qa') || rows[0];
    if (!top || isAndroid || !('IntersectionObserver' in window)) return;
    try { if (sessionStorage.getItem('fn_bar_off')) return; } catch (e) {}

    var css = document.createElement('style');
    css.textContent =
      '#fn-bar{position:fixed;left:0;right:0;bottom:0;z-index:50;background:rgba(14,21,36,.97);border-top:1px solid #24365a;' +
      'transform:translateY(110%);transition:transform .22s ease;padding:10px 0;padding-bottom:calc(10px + env(safe-area-inset-bottom))}' +
      '#fn-bar.on{transform:none}' +
      '#fn-bar .in{max-width:720px;margin:0 auto;padding:0 24px;display:flex;align-items:center;gap:14px}' +
      '#fn-bar p{flex:1;margin:0;color:#cfcfcf;font-size:14.5px;line-height:1.4}' +
      '#fn-bar p strong{color:#fff}#fn-bar p a{color:#8ab4ff}' +
      '#fn-bar .fn-btn{flex:none;display:inline-block;background:#3b82f6;color:#fff;text-decoration:none;border:1px solid #3b82f6;' +
      'border-radius:10px;padding:9px 16px;font-size:14.5px;font-weight:700;line-height:1.3;white-space:nowrap}' +
      '#fn-bar .fn-btn:hover{opacity:.92}' +
      '#fn-bar button{flex:none;background:none;border:0;color:#888;font-size:22px;line-height:1;cursor:pointer;padding:4px 2px}' +
      '#fn-bar button:hover{color:#e8e8e8}' +
      'body.fn-bar-on footer{padding-bottom:96px}' +
      '@media (max-width:560px){#fn-bar .in{padding:0 16px;gap:10px}#fn-bar p{font-size:13.5px}#fn-bar .wide{display:none}}' +
      '@media (prefers-reduced-motion:reduce){#fn-bar{transition:none}}';
    document.head.appendChild(css);

    var lead = os === 'ios' ? 'ios' : (rows[0].getAttribute('data-lead') || os);
    var bar = document.createElement('div');
    bar.id = 'fn-bar';
    bar.setAttribute('role', 'complementary');
    bar.setAttribute('aria-label', 'Download FastNet');
    var label = lead === 'ios' ? 'Get the iPhone app' : lead === 'windows' ? 'Download for Windows' : 'Download for Mac';
    var href = lead === 'ios' ? APP : lead === 'windows' ? '/windows' : '/download';
    var dl = lead === 'ios' ? 'ios-appstore' : lead;
    bar.innerHTML = '<div class="in"><p><strong>FastNet</strong> <span class="wide">puts your computer online through your iPhone’s own data. </span>' +
      (lead === 'ios' ? 'Start with the free iPhone app.' : 'Free for your first 2 hours.') + '</p>' +
      '<a class="fn-btn" href="' + href + '" data-download="' + dl + '">' + label + '</a>' +
      '<button type="button" aria-label="Close">×</button></div>';
    document.body.appendChild(bar);

    var text = bar.querySelector('p'), btn = bar.querySelector('a');
    if (lead === 'mac') {
      btn.addEventListener('click', function () {
        text.innerHTML = '<strong>FastNet.pkg is downloading.</strong> Next: <a href="/#setup">install ProxyDeck on your iPhone and connect</a>.';
        btn.remove();
      });
    }
    bar.querySelector('button').addEventListener('click', function () {
      bar.remove();
      document.body.classList.remove('fn-bar-on');
      try { sessionStorage.setItem('fn_bar_off', '1'); } catch (e) {}
    });

    var seen = {};
    function update() {
      var on = seen.top === false && !seen.end && top.getBoundingClientRect().bottom < 0;
      bar.classList.toggle('on', on);
      document.body.classList.toggle('fn-bar-on', on);
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { seen[e.target === top ? 'top' : 'end'] = e.isIntersecting; });
      update();
    });
    io.observe(top);
    var end = document.querySelector('.cta, .cta-box, .closing');
    if (end) io.observe(end);
  } catch (e) {}
})();
