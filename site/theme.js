'use strict';

/** 화면 모드 선택 — 자동(기기 설정을 따름)·밝게·어둡게.
 *  고른 값은 이 브라우저에 저장하고 <html data-theme="light|dark">로 건다(자동이면 속성 없음).
 *  색은 style.css가 :root[data-theme] 규칙으로 바꾼다. 첫 화면을 그리기 전에 적용되도록
 *  <head>에서 defer 없이 싣는다. 버튼은 상단 머리글 오른쪽 위에 단다. */
(() => {
  const KEY = 'pax-theme';
  const MODES = ['auto', 'light', 'dark'];
  const LABEL = { auto: '자동', light: '밝게', dark: '어둡게' };
  const ICON = { auto: '◐', light: '☀', dark: '☾' };

  function load() {
    try {
      const v = localStorage.getItem(KEY);
      return MODES.includes(v) ? v : 'auto';
    } catch { return 'auto'; }
  }

  function apply(mode) {
    const root = document.documentElement;
    if (mode === 'auto') delete root.dataset.theme;
    else root.dataset.theme = mode;
  }

  function save(mode) {
    try {
      if (mode === 'auto') localStorage.removeItem(KEY);
      else localStorage.setItem(KEY, mode);
    } catch { /* 저장소가 막힌 브라우저 — 이 페이지에서만 적용 */ }
  }

  let mode = load();
  apply(mode);

  function render(btn) {
    const next = MODES[(MODES.indexOf(mode) + 1) % MODES.length];
    btn.textContent = `${ICON[mode]} ${LABEL[mode]}`;
    btn.title = `화면 모드: ${LABEL[mode]} — 누르면 ${LABEL[next]}`;
    btn.setAttribute('aria-label', `화면 모드 ${LABEL[mode]}, 누르면 ${LABEL[next]}로 바꿉니다`);
  }

  function mount() {
    const header = document.querySelector('.site-header');
    if (!header || header.querySelector('.theme-toggle')) return;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'theme-toggle';
    render(btn);
    btn.addEventListener('click', () => {
      mode = MODES[(MODES.indexOf(mode) + 1) % MODES.length];
      apply(mode); save(mode); render(btn);
    });
    header.prepend(btn);
  }

  // 다른 탭에서 바꾸면 이 탭도 따라간다
  window.addEventListener('storage', (e) => {
    if (e.key !== KEY) return;
    mode = load(); apply(mode);
    const btn = document.querySelector('.theme-toggle');
    if (btn) render(btn);
  });

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mount);
  else mount();
})();
