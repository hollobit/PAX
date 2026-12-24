'use strict';

/** 기념일 배경 — 날짜표(SEASONS)에서 오늘(한국 시간)에 맞는 테마를 골라
 *  <html data-season="이름">을 달고, 화면 뒤에 장식 층(풍경·내리는 효과)을 깐다.
 *  본문·카드는 건드리지 않고 배경만 바꾼다. 배경색·풍경은 style.css의 [data-season] 규칙이 그린다.
 *
 *  새 기념일 추가: SEASONS에 한 줄 + style.css "기념일 배경" 구역에 같은 이름의 규칙.
 *    from/to — 'MM-DD'(해마다 반복) 또는 'YYYY-MM-DD'(음력 명절처럼 해마다 다른 날), 양 끝 포함.
 *    fall    — 내리는 효과: 'snow' | 'petal' | null.
 *    neon    — true면 상단 큰 제목을 단어별 컬러 네온사인으로(색은 style.css의 --neon-1~3).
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
    const words = h1.textContent.trim().split(/\s+/);
    h1.textContent = '';
    words.forEach((w, i) => {
      if (i) h1.append(' ');
      const span = document.createElement('span');
      span.className = 'neon-word';
      span.textContent = w;
      h1.append(span);
    });
    h1.classList.add('neon-title');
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
