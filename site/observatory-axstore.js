// 관측소 · AX혁신 스토어 섹션 — scripts/sync_axstore.py가 쓰는 data/axstore.json을 그린다.
// 스토어(axstore.aigov.go.kr)는 공공 깃랩 저장소를 기관별로 소개하는 목록이라,
// PAX와 얼마나 겹치는지(어느 분야·기관이 아카이브에 덜 들어왔는지)를 출처와 함께 보여 준다.
import { el, fetchJsonOr } from './pax-dom.js?v=b57d2715';

/** @param {number} n */
const num = (n) => Number(n || 0).toLocaleString('ko-KR');

/**
 * @param {string} label
 * @param {string} value
 * @param {string|null} note
 */
function card(label, value, note) {
  const box = el('div', 'obs-card');
  box.appendChild(el('p', 'obs-card__label', label));
  box.appendChild(el('p', 'obs-card__value', value));
  if (note) box.appendChild(el('p', 'obs-card__note', note));
  return box;
}

/**
 * 분야·기관 표 한 줄: 이름 · 스토어 건수 · PAX 겹침 막대.
 * @param {string} name
 * @param {number} listed
 * @param {number} inPax
 */
function overlapRow(name, listed, inPax) {
  const tr = document.createElement('tr');
  tr.appendChild(el('td', null, name));
  tr.appendChild(el('td', 'num', num(listed)));
  const td = el('td', 'axstore-overlap');
  const track = el('span', 'axstore-overlap__track');
  const fill = el('span', 'axstore-overlap__fill');
  const ratio = listed ? inPax / listed : 0;
  fill.style.width = `${Math.round(ratio * 100)}%`;
  track.appendChild(fill);
  td.appendChild(track);
  td.appendChild(el('span', 'axstore-overlap__val', `${num(inPax)}건 (${Math.round(ratio * 100)}%)`));
  tr.appendChild(td);
  return tr;
}

/**
 * @param {string} tableId
 * @param {Array<{listed:number,in_pax:number}>} rows
 * @param {(r:any)=>string} nameOf
 */
function fillTable(tableId, rows, nameOf) {
  const tbody = document.querySelector(`#${tableId} tbody`);
  if (!tbody) return;
  for (const r of rows) tbody.appendChild(overlapRow(nameOf(r), r.listed, r.in_pax));
}

async function renderAxstore() {
  const section = document.getElementById('axstore');
  if (!section) return;
  const d = await fetchJsonOr('./data/axstore.json');
  if (!d) {
    section.hidden = true;
    return;
  }
  const cards = document.getElementById('axstore-cards');
  const repo = d.repo_counts || {};
  cards.appendChild(card('스토어 소개 앱', `${num(d.listed)}건`,
    repo.total ? `공공 깃랩 저장소 전체 ${num(repo.total)}개 중 공개 ${num(repo.public)}개` : null));
  cards.appendChild(card('PAX와 겹침', `${num(d.in_pax)}건`,
    `스토어 앱 중 같은 저장소가 PAX 사례로 있는 것 (${Math.round((d.in_pax / (d.listed || 1)) * 100)}%)`));
  cards.appendChild(card('스토어 출처 사례', `${num(d.pax_with_axstore)}건`,
    `카드에 'AX혁신 스토어' 배지가 붙은 사례 · 스토어에서 선별 등재 ${num(d.pax_from_axstore)}건`));
  fillTable('axstore-fields', d.fields || [], (r) => r.field);
  fillTable('axstore-orgs', d.orgs || [], (r) => r.org);
  const src = document.getElementById('axstore-source');
  if (src && d.source) {
    const when = (d.source.store_synced_at || '').slice(0, 10);
    src.textContent = '';
    src.append('출처: ');
    const a = el('a', null, d.source.name);
    a.href = d.source.url;
    a.target = '_blank';
    a.rel = 'noopener';
    src.appendChild(a);
    src.append(` 공개 목록${when ? ` (스토어 동기화 ${when})` : ''}. ${d.source.note || ''}`);
  }
  const filterLink = document.getElementById('axstore-filter-link');
  if (filterLink) filterLink.href = `./?src=${encodeURIComponent('AX혁신 스토어')}`;
}

renderAxstore().catch((err) => console.warn('AX혁신 스토어 섹션 로드 실패:', err.message));
