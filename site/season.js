'use strict';

/** 기념일 배경 — 날짜표(SEASONS)에서 오늘(한국 시간)에 맞는 테마를 골라
 *  <html data-season="이름">을 달고, 화면 뒤에 장식 층(풍경·내리는 효과)을 깐다.
 *  본문·카드는 건드리지 않고 배경만 바꾼다. 배경색·풍경은 style.css의 [data-season] 규칙이 그린다.
 *
 *  새 기념일 추가: SEASONS에 한 줄 + style.css "기념일 배경" 구역에 같은 이름의 규칙.
 *    from/to — 'MM-DD'(해마다 반복) 또는 'YYYY-MM-DD'(음력 명절처럼 해마다 다른 날), 양 끝 포함.
 *    fall    — 내리는 효과: 'snow' | 'petal' | null.
 *    neon    — true면 상단 큰 제목을 글자별 컬러 네온사인으로(색은 style.css의 --neon-1~3, 트리 전구처럼 여러 방식으로 반짝임).
 *  미리보기: 주소 끝에 ?season=christmas (끄기는 ?season=none) — 그 탭에서만 유지된다.
 *  움직임 줄이기 설정이면 내리는 효과는 멈춘 그림으로 그린다. */
(() => {
  const SEASONS = [
    { name: 'christmas', from: '12-20', to: '12-26', fall: 'snow', neon: true },
  ];
  const PREVIEW_KEY = 'pax-season-preview';

  function todayKst() {
    // 'YYYY-MM-DD' — 방문자 기기 시간대와 무관하게 한국 날짜로 판단
    return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul' }).format(new Date());
  }

  function inWindow(season, ymd) {
    const md = ymd.slice(5);
    const full = (d) => d.length === 10;
    if (full(season.from) || full(season.to)) {
      return ymd >= season.from && ymd <= season.to;
    }
    // 12-28 ~ 01-03처럼 해를 넘기는 구간도 처리
    return season.from <= season.to
      ? md >= season.from && md <= season.to
      : md >= season.from || md <= season.to;
  }

  function pickSeason() {
    let preview = null;
    try {
      const q = new URLSearchParams(location.search).get('season');
      if (q) sessionStorage.setItem(PREVIEW_KEY, q);
      preview = sessionStorage.getItem(PREVIEW_KEY);
    } catch { /* 저장소가 막힌 브라우저 — 미리보기 없이 날짜로만 */ }
    if (preview === 'none') return null;
    if (preview) return SEASONS.find((s) => s.name === preview) || null;
    const ymd = todayKst();
    return SEASONS.find((s) => inWindow(s, ymd)) || null;
  }

  const season = pickSeason();
  if (!season) return;
  document.documentElement.dataset.season = season.name;

  function mountLayer() {
    if (document.querySelector('.season-layer')) return;
    const layer = document.createElement('div');
    layer.className = 'season-layer';
    layer.setAttribute('aria-hidden', 'true');
    const scene = document.createElement('div');
    scene.className = 'season-scene';
    layer.appendChild(scene);
    document.body.prepend(layer);
    if (season.fall) startFall(layer, season.fall);
    if (season.neon) neonTitle();
  }

  function neonTitle() {
    // 사례 상세 페이지는 제목이 길어 빼고, 목록 페이지의 큰 제목만 네온으로 바꾼다
    if (document.querySelector('.case-page')) return;
    const h1 = document.querySelector('.site-header h1');
    if (!h1 || h1.classList.contains('neon-title') || h1.children.length) return;
    const text = h1.textContent.trim();
    const COLORS = 3;                       // style.css --neon-1~3
    const pick = () => 1 + Math.floor(Math.random() * COLORS);
    const chars = [];
    h1.textContent = '';
    h1.setAttribute('aria-label', text);    // 화면 낭독기는 글자 조각 대신 제목 전체를 읽는다
    text.split(/\s+/).forEach((w, i) => {
      if (i) h1.append(' ');
      const word = document.createElement('span');   // 단어 안에서 줄이 끊기지 않게 묶는다
      word.className = 'neon-word';
      word.setAttribute('aria-hidden', 'true');
      for (const ch of w) {
        const c = document.createElement('span');
        c.className = 'neon-char';
        c.dataset.c = pick();
        c.textContent = ch;
        word.append(c);
        chars.push(c);
      }
      h1.append(word);
    });
    h1.classList.add('neon-title');
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;

    // 크리스마스트리 전구처럼 여러 반짝임 방식을 몇 초마다 바꿔 가며 돌린다
    chars.forEach((c, i) => c.style.setProperty('--i', i));
    const MODE_CLASSES = ['neon-mode-chase', 'neon-mode-alt-a', 'neon-mode-alt-b', 'neon-mode-wave', 'neon-mode-breathe'];
    let timers = [];
    const later = (fn, ms) => timers.push(setTimeout(fn, ms));
    const every = (fn, ms) => timers.push(setInterval(fn, ms));
    function clearMode() {
      timers.forEach((t) => { clearTimeout(t); clearInterval(t); });
      timers = [];
      h1.classList.remove(...MODE_CLASSES);
      chars.forEach((c) => c.classList.remove('neon-on', 'neon-blink'));
    }
    function blink(c) {
      c.classList.remove('neon-blink');
      void c.offsetWidth;                   // 같은 글자를 연달아 골라도 애니메이션을 다시 시작
      c.classList.add('neon-blink');
    }
    const MODES = {
      // 무작위 반짝임: 몇 글자씩 깜빡이며 절반은 색이 바뀐다
      twinkle() {
        const tick = () => {
          const n = 1 + Math.floor(Math.random() * 3);
          for (let k = 0; k < n; k++) {
            const c = chars[Math.floor(Math.random() * chars.length)];
            blink(c);
            if (Math.random() < 0.5) c.dataset.c = pick();
          }
          later(tick, 200 + Math.random() * 450);
        };
        tick();
      },
      // 쫓아가기: 불이 왼쪽에서 오른쪽으로 한 글자씩 달려간다
      chase() {
        h1.classList.add('neon-mode-chase');
        let i = 0;
        every(() => {
          chars.forEach((c) => c.classList.remove('neon-on'));
          for (let k = 0; k < 3; k++) chars[(i + k) % chars.length].classList.add('neon-on');
          i = (i + 1) % chars.length;
        }, 110);
      },
      // 번갈아 켜기: 홀수·짝수 글자가 교대로
      alternate() {
        let a = true;
        const flip = () => {
          h1.classList.toggle('neon-mode-alt-a', a);
          h1.classList.toggle('neon-mode-alt-b', !a);
          a = !a;
        };
        flip(); every(flip, 450);
      },
      // 물결: 밝기가 글자를 따라 흘러간다(CSS 애니메이션 지연)
      wave() { h1.classList.add('neon-mode-wave'); },
      // 색 돌리기: 빨강→초록→금색이 글자를 따라 옆으로 밀려간다
      rotate() {
        let step = 0;
        every(() => {
          step = (step + 1) % COLORS;
          chars.forEach((c, i) => { c.dataset.c = 1 + ((i + step) % COLORS); });
        }, 380);
      },
      // 숨쉬기: 전체가 천천히 밝아졌다 어두워진다, 가끔 전체 번쩍
      breathe() {
        h1.classList.add('neon-mode-breathe');
        every(() => {
          if (Math.random() < 0.35) { h1.classList.remove('neon-surge'); void h1.offsetWidth; h1.classList.add('neon-surge'); }
        }, 1200);
      },
    };
    const order = Object.keys(MODES);
    let current = -1, cycle = 0;
    function nextMode() {
      clearMode();
      // 바로 앞 방식은 피해서 무작위로 고른다
      let k;
      do { k = Math.floor(Math.random() * order.length); } while (k === current && order.length > 1);
      current = k;
      h1.dataset.neonMode = order[k];
      MODES[order[k]]();
      clearTimeout(cycle);
      cycle = setTimeout(nextMode, 5500 + Math.random() * 2500);
    }
    nextMode();
    document.addEventListener('visibilitychange', () => {
      clearTimeout(cycle);
      clearMode();
      if (!document.hidden) nextMode();
    });
  }

  function startFall(layer, kind) {
    const canvas = document.createElement('canvas');
    canvas.className = 'season-fall';
    layer.appendChild(canvas);
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let w = 0, h = 0, flakes = [];

    function color() {
      // 색은 CSS 변수로 받는다(밝은·어두운 화면마다 다름)
      return getComputedStyle(document.documentElement).getPropertyValue('--season-flake').trim()
        || 'rgba(255,255,255,0.85)';
    }
    let fill = color();

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = window.innerWidth; h = window.innerHeight;
      canvas.width = w * dpr; canvas.height = h * dpr;
      canvas.style.width = `${w}px`; canvas.style.height = `${h}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      // 화면 넓이에 비례한 개수 — 휴대폰에서는 적게
      const n = Math.round(Math.min(140, Math.max(40, (w * h) / 14000)));
      flakes = Array.from({ length: n }, () => newFlake(true));
    }

    function newFlake(anywhere) {
      const r = kind === 'petal' ? 3 + Math.random() * 3 : 0.8 + Math.random() * 2.6;
      return {
        x: Math.random() * w,
        y: anywhere ? Math.random() * h : -10,
        r,
        vy: 0.25 + r * 0.22,          // 큰 눈송이가 더 빨리(가까워 보이게)
        drift: Math.random() * Math.PI * 2,
        sway: 0.3 + Math.random() * 0.6,
      };
    }

    function draw() {
      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = fill;
      for (const f of flakes) {
        ctx.beginPath();
        if (kind === 'petal') ctx.ellipse(f.x, f.y, f.r, f.r * 0.6, f.drift, 0, Math.PI * 2);
        else ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    function step() {
      for (let i = 0; i < flakes.length; i++) {
        const f = flakes[i];
        f.drift += 0.01;
        f.y += f.vy;
        f.x += Math.sin(f.drift) * f.sway;
        if (f.y > h + 10 || f.x < -20 || f.x > w + 20) flakes[i] = newFlake(false);
      }
      draw();
    }

    resize();
    window.addEventListener('resize', () => { resize(); if (still) draw(); });
    matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', () => { fill = color(); });
    new MutationObserver(() => { fill = color(); })
      .observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    if (still) { draw(); return; }

    let raf = 0;
    const loop = () => { step(); raf = requestAnimationFrame(loop); };
    // 탭이 가려지면 멈춰 배터리를 아낀다
    document.addEventListener('visibilitychange', () => {
      cancelAnimationFrame(raf);
      if (!document.hidden) raf = requestAnimationFrame(loop);
    });
    raf = requestAnimationFrame(loop);
  }

  if (document.body) mountLayer();
  else document.addEventListener('DOMContentLoaded', mountLayer);
})();
