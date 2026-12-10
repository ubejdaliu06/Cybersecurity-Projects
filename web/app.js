'use strict';

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const levels = {foundations: 'Bazat', beginner: 'Fillestar', intermediate: 'Mesatar', advanced: 'Avancuar'};
const state = {projects: [], filter: 'all', view: 'projects', current: null, lab: {active: false, port: null}, results: null};
const documentRequests = new WeakMap();
let toastTimer;

function loadProgress() {
  try {
    const data = JSON.parse(localStorage.getItem('cyberlab-progress') || '{}');
    return {saved: new Set(Array.isArray(data.saved) ? data.saved : []), completed: new Set(Array.isArray(data.completed) ? data.completed : [])};
  } catch { return {saved: new Set(), completed: new Set()}; }
}
const progress = loadProgress();
function persistProgress() {
  try { localStorage.setItem('cyberlab-progress', JSON.stringify({saved: [...progress.saved], completed: [...progress.completed]})); }
  catch { toast('Shfletuesi nuk lejon ruajtjen e progresit në këtë sesion.'); }
  updateProgress();
}
function toast(message) {
  clearTimeout(toastTimer);
  $('#toast').textContent = message;
  $('#toast').hidden = false;
  toastTimer = setTimeout(() => { $('#toast').hidden = true; }, 4000);
}
function icon(name) { return `<svg aria-hidden="true"><use href="#i-${name}"/></svg>`; }
function escapeHTML(value) { return String(value).replace(/[&<>"']/g, char => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[char])); }
async function api(path, payload) {
  const response = await fetch(path, payload === undefined ? {signal: AbortSignal.timeout(45000)} : {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload), signal: AbortSignal.timeout(45000)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Kërkesa dështoi. Provo përsëri.');
  return data;
}
function showError(selector, error) { const node = $(selector); node.textContent = error.message || 'Lidhja me faqen lokale u ndërpre. Rihape nga launcher-i.'; node.hidden = false; }
function updateProgress() {
  const count = state.projects.filter(project => progress.completed.has(project.id)).length;
  $('#stat-done').textContent = count;
  $('#progress-copy').textContent = `${count} nga ${state.projects.length} projekte të përfunduara`;
  $('#progress-fill').style.width = `${state.projects.length ? count / state.projects.length * 100 : 0}%`;
}
function duration(value) { return value.replace(/h$/, ' orë').replace(/d$/, ' ditë').replace(/w$/, ' javë'); }
function renderProjects() {
  const query = $('#project-search').value.toLocaleLowerCase('sq').trim();
  const savedOnly = $('#saved-only').checked;
  let projects = state.projects.filter(project => (state.filter === 'all' || project.level === state.filter) && (!savedOnly || progress.saved.has(project.id)) && `${project.title} ${project.description} ${project.topics} ${project.technologies.join(' ')}`.toLocaleLowerCase('sq').includes(query));
  if ($('#project-sort').value === 'title') projects.sort((a, b) => a.title.localeCompare(b.title));
  if ($('#project-sort').value === 'saved') projects.sort((a, b) => Number(progress.saved.has(b.id)) - Number(progress.saved.has(a.id)));
  $('#result-count').textContent = `${projects.length} nga ${state.projects.length} projekte`;
  $('#empty-state').hidden = projects.length > 0;
  $('#project-grid').setAttribute('aria-busy', 'false');
  $('#project-grid').innerHTML = projects.map(project => {
    const scanner = project.id === 'simple-port-scanner';
    const saved = progress.saved.has(project.id);
    const done = progress.completed.has(project.id);
    return `<article class="project-card${scanner ? ' featured' : ''}">${done ? '<span class="complete-label">PËRFUNDUAR</span>' : ''}<div class="card-top"><span class="project-glyph">${icon(scanner ? 'radar' : project.has_source ? 'code' : 'book')}</span><div class="card-top-right"><span class="level-badge ${project.level}">${levels[project.level]}</span><button class="icon-button${saved ? ' saved' : ''}" data-save="${escapeHTML(project.id)}" aria-label="${saved ? 'Hiqe nga të ruajturat' : 'Ruaje projektin'}: ${escapeHTML(project.title)}" aria-pressed="${saved}">${icon('mark')}</button></div></div><h3>${escapeHTML(project.title)}</h3><p class="description">${escapeHTML(project.description)}</p><div class="card-tags">${project.technologies.slice(0, 3).map(tech => `<span>${escapeHTML(tech)}</span>`).join('')}<span>${project.has_source ? 'Me kod burimor' : 'Udhëzim'}</span></div><div class="card-bottom"><span>${icon('clock')}${escapeHTML(duration(project.duration) || 'Me ritmin tënd')}</span><button class="card-open" data-open="${escapeHTML(project.id)}" aria-label="Hap projektin ${escapeHTML(project.title)}">${scanner ? 'Hap projektin & laboratorin' : 'Eksploro projektin'}</button></div></article>`;
  }).join('');
  $$('[data-filter]').forEach(button => { const active = button.dataset.filter === state.filter; button.classList.toggle('selected', active); button.setAttribute('aria-pressed', String(active)); });
}
function filterProjects(level) { state.filter = level; setView('projects'); renderProjects(); $('#catalog-title').scrollIntoView({block: 'start'}); }
function resetFilters() { state.filter = 'all'; $('#project-search').value = ''; $('#saved-only').checked = false; renderProjects(); }
function changeURL(params) { const url = new URL(location.href); url.search = new URLSearchParams(params).toString(); history.pushState({}, '', url); }
function closeMenu() { $('#sidebar').classList.remove('is-open'); $('#menu-button').setAttribute('aria-expanded', 'false'); }
function setView(view, updateURL = true) {
  if (!['projects', 'scanner', 'roadmaps', 'resources', 'document'].includes(view)) view = 'projects';
  if ($('#project-dialog').open) $('#project-dialog').close();
  state.view = view;
  $('#projects-view').hidden = view !== 'projects';
  $('#scanner-view').hidden = view !== 'scanner';
  $('#reading-view').hidden = !['roadmaps', 'resources', 'document'].includes(view);
  const title = {projects: 'Projektet', scanner: 'Port Scanner', roadmaps: 'Rrugët e karrierës', resources: 'Burimet mësimore', document: 'Leximi'}[view];
  $('#breadcrumb-current').textContent = title;
  document.title = `${title} · Cyber Lab`;
  $$('[data-view]').forEach(link => { const active = link.dataset.view === view; link.classList.toggle('active', active); if (active) link.setAttribute('aria-current', 'page'); else link.removeAttribute('aria-current'); });
  closeMenu();
  if (updateURL) changeURL(view === 'projects' ? {} : {view});
  if (view === 'roadmaps' || view === 'resources') {
    $('#reading-title').textContent = title;
    $('#reading-description').textContent = view === 'roadmaps' ? 'Zgjidh drejtimin tënd. Dhjetë rrugë karriere me aftësi dhe certifikime për secilën.' : 'Mjete, kurse dhe komunitete nga biblioteka origjinale. Materialet janë në anglisht.';
    loadDocument(view === 'roadmaps' ? 'ROADMAPS/README.md' : 'RESOURCES/README.md', $('#reading-content'));
  }
  if (view === 'scanner') refreshLab();
}
function moduleTitle(title) {
  const names = {overview: 'Hyrje & përgatitja', concepts: 'Konceptet kryesore', architecture: 'Arkitektura', implementation: 'Implementimi', challenges: 'Sfidat praktike'};
  const key = Object.keys(names).find(name => title.toLowerCase().includes(name));
  return key ? names[key] : title;
}
function updateCompleteButton() {
  const done = progress.completed.has(state.current.id);
  $('#complete-project span').textContent = done ? 'Përfunduar · zhbëje' : 'Shëno si të përfunduar';
  $('#complete-project').setAttribute('aria-pressed', String(done));
}
function openProject(id, updateURL = true) {
  const project = state.projects.find(item => item.id === id);
  if (!project) { toast('Projekti nuk u gjet.'); return; }
  state.current = project;
  $('#dialog-title').textContent = project.title;
  $('#dialog-description').textContent = project.description;
  $('#dialog-level').textContent = `${levels[project.level]} · ${project.has_source ? 'Me kod burimor' : 'Udhëzim'}`;
  $('#dialog-level').className = `level-badge ${project.level}`;
  $('#dialog-github').href = project.github;
  $('#dialog-scanner').hidden = project.id !== 'simple-port-scanner';
  updateCompleteButton();
  const modules = [{title: 'Përmbledhja e projektit', path: project.document}, ...project.modules].filter(module => module.path);
  $('#module-nav').replaceChildren();
  modules.forEach((module, index) => {
    const button = document.createElement('button');
    button.textContent = index === 0 ? module.title : moduleTitle(module.title);
    button.classList.toggle('selected', index === 0);
    button.addEventListener('click', () => { $$('.module-nav button').forEach(item => item.classList.toggle('selected', item === button)); loadDocument(module.path, $('#project-document')); });
    $('#module-nav').append(button);
  });
  if (!$('#project-dialog').open) $('#project-dialog').showModal();
  if (modules.length) loadDocument(modules[0].path, $('#project-document'));
  else $('#project-document').textContent = 'Për këtë projekt, udhëzimi gjendet në GitHub.';
  if (updateURL) changeURL({view: state.view, project: id});
}
function closeProject() {
  const url = new URL(location.href);
  url.searchParams.delete('project');
  history.replaceState({}, '', url);
  $('#project-dialog').close();
}

// Markdown is rendered with DOM nodes. Repository HTML never enters the page as HTML.
function docLink(raw, basePath) {
  if (/^https?:\/\//i.test(raw)) return {href: raw};
  if (raw.startsWith('#')) return {anchor: raw.slice(1)};
  if (/^[a-z][a-z0-9+.-]*:/i.test(raw) || raw.startsWith('//')) return {};
  const url = new URL(raw, `https://local.invalid/${basePath}`);
  const path = decodeURIComponent(url.pathname).replace(/^\//, '');
  if (path.endsWith('.md')) return {document: path, hash: url.hash};
  return {href: `https://github.com/CarterPerez-dev/Cybersecurity-Projects/tree/main/${path}${url.hash}`};
}
function renderInline(parent, text, path) {
  const plain = value => value.replace(/<br\s*\/?>/gi, ' · ').replace(/<[^>]*>/g, '').replace(/\\\|/g, '|');
  const pattern = /(!?\[[^\]]*\]\((?:[^\s()]|\([^()]*\))*\)|`[^`]+`|\*\*[^*]+\*\*|__[^_]+__|\*[^*\n]+\*)/g;
  let end = 0;
  for (const match of text.matchAll(pattern)) {
    parent.append(document.createTextNode(plain(text.slice(end, match.index))));
    const token = match[0];
    if (token.startsWith('![')) {
      // Badge images add noise and external requests; their meaningful label remains.
      const label = token.match(/^!\[([^\]]*)\]/)[1];
      if (label && !/^(https?:|License:|Cybersecurity|Step|Foundations|Beginner|Intermediate|Advanced)/i.test(label)) {
        const span = document.createElement('span'); span.className = 'doc-image-label'; span.textContent = ` ${label} `; parent.append(span);
      }
    } else if (token.startsWith('[')) {
      const parts = token.match(/^\[([^\]]*)\]\((.*)\)$/);
      const destination = docLink(parts[2], path);
      if (destination.href || destination.document || destination.anchor !== undefined) {
        const link = document.createElement('a'); link.textContent = parts[1];
        if (destination.document) { link.href = `/?view=document&doc=${encodeURIComponent(destination.document)}${destination.hash || ''}`; link.dataset.document = destination.document; if (destination.hash) link.dataset.anchor = destination.hash.slice(1); }
        else if (destination.anchor !== undefined) { link.href = `#${destination.anchor}`; link.dataset.anchor = destination.anchor; }
        else { link.href = destination.href; link.target = '_blank'; link.rel = 'noopener noreferrer'; }
        parent.append(link);
      } else parent.append(document.createTextNode(parts[1]));
    } else {
      const tag = token.startsWith('`') ? 'code' : token.startsWith('**') || token.startsWith('__') ? 'strong' : 'em';
      const node = document.createElement(tag); const trim = tag === 'strong' ? 2 : 1;
      if (tag === 'code') node.textContent = token.slice(trim, -trim);
      else renderInline(node, token.slice(trim, -trim), path);
      parent.append(node);
    }
    end = match.index + token.length;
  }
  parent.append(document.createTextNode(plain(text.slice(end))));
}
function headingID(text) { return text.toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, '').trim().replace(/\s+/g, '-'); }
function renderMarkdown(content, container, path) {
  const fragment = document.createDocumentFragment();
  const note = document.createElement('p'); note.className = 'doc-note'; note.textContent = 'DOKUMENTI ORIGJINAL · ANGLISHT · ' + path; fragment.append(note);
  const lines = content.replace(/\r/g, '').split('\n');
  let code = null, list = null, table = null;
  for (let index = 0; index < lines.length; index++) {
    const line = lines[index];
    if (/^\s*(```|~~~)/.test(line)) {
      if (code) code = null;
      else { const pre = document.createElement('pre'); code = document.createElement('code'); pre.append(code); fragment.append(pre); }
      list = null; table = null; continue;
    }
    if (code) { code.append(document.createTextNode(line + '\n')); continue; }
    if (!line.trim()) { list = null; table = null; continue; }
    if (/^\s*<\/?[a-z]/i.test(line) && !line.replace(/<[^>]*>/g, '').trim()) continue;
    const heading = line.match(/^(#{1,6})\s+(.+)/);
    if (heading) { const node = document.createElement(`h${heading[1].length}`); node.id = headingID(heading[2]); renderInline(node, heading[2], path); fragment.append(node); list = null; table = null; continue; }
    if (/^\s*([-*_])(?:\s*\1){2,}\s*$/.test(line)) { fragment.append(document.createElement('hr')); list = null; table = null; continue; }
    if (line.trim().startsWith('|')) {
      if (/^\s*\|?[\s:|-]+\|\s*$/.test(line)) continue;
      if (!table) { const wrapper = document.createElement('div'); wrapper.className = 'table-scroll'; table = document.createElement('table'); wrapper.append(table); fragment.append(wrapper); }
      const row = document.createElement('tr');
      line.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).forEach(cell => { const node = document.createElement(table.rows.length ? 'td' : 'th'); if (node.tagName === 'TH') node.scope = 'col'; renderInline(node, cell.trim(), path); row.append(node); });
      table.append(row); continue;
    }
    table = null;
    const item = line.match(/^\s*(?:([-*+])|\d+[.)])\s+(.+)/);
    if (item) { const tag = item[1] ? 'UL' : 'OL'; if (!list || list.tagName !== tag) { list = document.createElement(tag); fragment.append(list); } const li = document.createElement('li'); renderInline(li, item[2], path); list.append(li); continue; }
    list = null;
    const quote = line.match(/^>\s?(.*)/);
    const node = document.createElement(quote ? 'blockquote' : 'p');
    renderInline(node, quote ? quote[1] : line, path); fragment.append(node);
  }
  container.replaceChildren(fragment);
}
async function loadDocument(path, container, anchor) {
  const requestID = Symbol(); documentRequests.set(container, requestID);
  container.textContent = 'Po hapet materiali…'; container.setAttribute('aria-busy', 'true');
  try {
    const data = await api(`/api/document?path=${encodeURIComponent(path)}`);
    if (documentRequests.get(container) !== requestID) return;
    renderMarkdown(data.content, container, path);
    if (anchor) scrollToAnchor(container, anchor);
    else if (container === $('#project-document')) $('#module-nav').scrollIntoView({block: 'nearest'});
  } catch (error) { if (documentRequests.get(container) === requestID) { container.textContent = error.message; const retry = document.createElement('button'); retry.className = 'secondary'; retry.textContent = 'Provo përsëri'; retry.addEventListener('click', () => loadDocument(path, container, anchor)); container.append(document.createElement('br'), retry); } }
  finally { if (documentRequests.get(container) === requestID) container.setAttribute('aria-busy', 'false'); }
}
function scrollToAnchor(container, id) { const target = $$('[id]', container).find(node => node.id === decodeURIComponent(id)); if (target) target.scrollIntoView({block: 'start'}); }

function renderLab(data) {
  state.lab = data;
  $('#lab-state').textContent = data.active ? 'NË DËGJIM' : 'JOAKTIV';
  $('#lab-state').className = `state-badge${data.active ? ' open' : ''}`;
  $('#lab-address').textContent = `127.0.0.1 : ${data.port || '—'}`;
  $('#lab-toggle').textContent = data.active ? 'Mbyll portën e provës' : 'Hap portën e provës';
  $('#lab-use').disabled = !data.port;
  $('#lab-message').textContent = data.active ? 'Dëgjuesi është aktiv. Përdore këtë portë në skanim: pritet OPEN.' : data.port ? 'Dëgjuesi u mbyll. Skano të njëjtën portë me pritje 3 sekonda: pritet CLOSED.' : 'Porta zgjidhet automatikisht. Shërbimet e tua mbeten të paprekura.';
}
async function refreshLab() { try { renderLab(await api('/api/lab')); } catch (error) { showError('#scan-error', error); } }
function useLab() { $('#scan-target').value = '127.0.0.1'; $('#scan-ports').value = String(state.lab.port); $('#scan-timeout').value = '3'; }
async function toggleLab() {
  $('#lab-toggle').disabled = true;
  $('#scan-error').hidden = true;
  try { const data = await api('/api/lab', {action: state.lab.active ? 'stop' : 'start'}); renderLab(data); useLab(); }
  catch (error) { showError('#scan-error', error); }
  finally { $('#lab-toggle').disabled = false; }
}
async function runScan(event) {
  event.preventDefault();
  if ($('#scan-submit').disabled) return;
  $('#scan-error').hidden = true;
  $('#scan-submit').disabled = true;
  $('#scan-submit').textContent = 'Duke skanuar…';
  $('#scan-status').textContent = 'Po testohen lidhjet TCP…';
  $('#results-content').setAttribute('aria-busy', 'true');
  $('#export-results').disabled = true;
  try {
    const data = await api('/api/scan', {target: $('#scan-target').value.trim(), ports: $('#scan-ports').value.trim(), timeout: Number($('#scan-timeout').value)});
    state.results = data;
    $('#scan-summary').innerHTML = [['open', 'të hapura'], ['closed', 'të mbyllura'], ['filtered', 'pa përgjigje'], ['error', 'gabime']].map(([key, label]) => `<span><b>${data.summary[key]}</b> ${label}</span>`).join('');
    $('#scan-rows').innerHTML = data.results.map(result => `<tr><td>${result.port} / tcp</td><td><span class="state-badge ${result.state === 'ERROR' ? 'error-state' : result.state.toLowerCase()}">${escapeHTML(result.state)}</span></td><td>${escapeHTML(result.service)}</td><td>${result.latency_ms.toFixed(1)} ms</td></tr>`).join('');
    $('#results-empty').hidden = true;
    $('#results-content').hidden = false;
    $('#export-results').disabled = false;
    $('#scan-status').textContent = `${data.address} · ${data.summary.total} porta · ${(data.elapsed_ms / 1000).toFixed(2)} s`;
    $('#results-title').scrollIntoView({block: 'nearest'});
  } catch (error) { showError('#scan-error', error); $('#scan-status').textContent = state.results ? 'Skanimi dështoi · poshtë janë rezultatet e mëparshme' : 'Skanimi dështoi'; }
  finally { $('#scan-submit').disabled = false; $('#scan-submit').innerHTML = `${icon('play')}Nis skanimin`; $('#results-content').setAttribute('aria-busy', 'false'); $('#export-results').disabled = !state.results; }
}
function exportResults() {
  if (!state.results) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(state.results, null, 2)], {type: 'application/json'}));
  const link = document.createElement('a'); link.href = url; link.download = `cyberlab-scan-${Date.now()}.json`; link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function route() {
  const params = new URLSearchParams(location.search);
  setView(params.get('view') || 'projects', false);
  if (params.get('doc')) { setView('document', false); $('#reading-title').textContent = params.get('doc').split('/').pop().replace(/\.md$/, '').replace(/[._-]/g, ' '); $('#reading-description').textContent = 'Materiali origjinal në anglisht. Lidhjet e kapitujve hapen brenda bibliotekës.'; loadDocument(params.get('doc'), $('#reading-content'), location.hash.slice(1)); }
  if (params.get('project')) openProject(params.get('project'), false);
}

// A small native canvas connection map: no network requests, assets or dependencies.
function drawNetwork() {
  const canvas = $('#network-canvas'); const context = canvas.getContext('2d');
  if (!context) return;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let frame = 0, raf = 0;
  const pointer = {x: 0.5, y: 0.5};
  canvas.addEventListener('pointermove', event => { const box = canvas.getBoundingClientRect(); pointer.x = (event.clientX - box.left) / box.width; pointer.y = (event.clientY - box.top) / box.height; if (motion.matches) draw(); });
  function draw() {
    const box = canvas.getBoundingClientRect(); if (!box.width || !box.height) return;
    const ratio = Math.min(devicePixelRatio, 2); const width = box.width, height = box.height;
    if (canvas.width !== Math.round(width * ratio) || canvas.height !== Math.round(height * ratio)) { canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio); }
    context.setTransform(ratio, 0, 0, ratio, 0, 0); context.clearRect(0, 0, width, height);
    const cx = width * .51, cy = height * .52, radius = Math.min(width * .39, height * .41);
    context.strokeStyle = '#93bb6c16'; context.lineWidth = 1;
    for (let ring = 1; ring <= 3; ring++) { context.beginPath(); context.ellipse(cx, cy, radius * ring / 3, radius * .6 * ring / 3, -.28, 0, Math.PI * 2); context.stroke(); }
    const points = [];
    for (let i = 0; i < 64; i++) { const a = i * 2.39996 + (motion.matches ? 0 : frame * .0007); const r = Math.sqrt((i + 1) / 64) * radius; points.push({x: cx + Math.cos(a) * r + (pointer.x - .5) * (i % 3) * 5, y: cy + Math.sin(a) * r * .67 + Math.cos(a * 2) * 9, z: i % 5}); }
    points.forEach((point, i) => {
      points.slice(i + 1).forEach(next => { const distance = Math.hypot(point.x - next.x, point.y - next.y); if (distance < radius * .42) { context.strokeStyle = `rgba(175,222,137,${.14 * (1 - distance / (radius * .42))})`; context.beginPath(); context.moveTo(point.x, point.y); context.lineTo(next.x, next.y); context.stroke(); } });
      context.fillStyle = point.z === 0 ? '#c3f799' : '#71895f'; context.beginPath(); context.arc(point.x, point.y, point.z === 0 ? 2.1 : 1.1, 0, Math.PI * 2); context.fill();
      if (i % 13 === 0) { context.font = '8px Consolas,monospace'; context.fillStyle = '#a9c28c'; context.fillText([':443', ':22', ':8080', ':80', 'TCP'][Math.floor(i / 13)], point.x + 7, point.y - 6); }
    });
    context.strokeStyle = '#b6f590'; context.lineWidth = 1.2; context.beginPath(); context.arc(cx, cy, 13, 0, Math.PI * 2); context.stroke(); context.fillStyle = '#b6f590'; context.beginPath(); context.arc(cx, cy, 3, 0, Math.PI * 2); context.fill();
    frame++; if (!motion.matches && !document.hidden && !$('#projects-view').hidden) raf = requestAnimationFrame(draw);
  }
  function restart() { cancelAnimationFrame(raf); draw(); }
  new ResizeObserver(restart).observe(canvas); document.addEventListener('visibilitychange', restart); motion.addEventListener('change', restart);
}

$$('[data-view]').forEach(link => link.addEventListener('click', event => { event.preventDefault(); setView(link.dataset.view); window.scrollTo(0, 0); }));
$$('[data-level]').forEach(button => button.addEventListener('click', () => filterProjects(button.dataset.level)));
$$('[data-filter]').forEach(button => button.addEventListener('click', () => { state.filter = button.dataset.filter; renderProjects(); }));
$('#project-search').addEventListener('input', renderProjects);
$('#project-sort').addEventListener('change', renderProjects);
$('#saved-only').addEventListener('change', renderProjects);
$('#reset-filters').addEventListener('click', resetFilters);
$('#hero-scanner').addEventListener('click', () => { setView('scanner'); window.scrollTo(0, 0); });
$('#dialog-scanner').addEventListener('click', () => { setView('scanner'); window.scrollTo(0, 0); });
$('#project-grid').addEventListener('click', event => {
  const save = event.target.closest('[data-save]');
  if (save) { const id = save.dataset.save; if (progress.saved.has(id)) progress.saved.delete(id); else progress.saved.add(id); persistProgress(); renderProjects(); const replacement = $$('[data-save]').find(button => button.dataset.save === id); if (replacement) replacement.focus({preventScroll: true}); return; }
  const open = event.target.closest('[data-open]'); if (open) openProject(open.dataset.open);
});
$('#complete-project').addEventListener('click', () => { const id = state.current.id; if (progress.completed.has(id)) progress.completed.delete(id); else progress.completed.add(id); persistProgress(); updateCompleteButton(); renderProjects(); });
$('#close-dialog').addEventListener('click', closeProject);
$('#project-dialog').addEventListener('cancel', event => { event.preventDefault(); closeProject(); });
$('#project-dialog').addEventListener('close', () => { if ($('#project-dialog').open) return; const url = new URL(location.href); if (url.searchParams.has('project')) { url.searchParams.delete('project'); history.replaceState({}, '', url); } });
$('#project-dialog').addEventListener('click', event => { if (event.target === $('#project-dialog')) { const box = event.target.getBoundingClientRect(); if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) closeProject(); } });
$('#scanner-docs').addEventListener('click', event => { event.preventDefault(); openProject('simple-port-scanner'); });
$('#scan-form').addEventListener('submit', runScan);
$('#lab-toggle').addEventListener('click', toggleLab);
$('#lab-use').addEventListener('click', () => { useLab(); $('#scan-submit').focus(); });
$('#export-results').addEventListener('click', exportResults);
$('#menu-button').addEventListener('click', () => { const open = $('#sidebar').classList.toggle('is-open'); $('#menu-button').setAttribute('aria-expanded', String(open)); });
document.addEventListener('click', event => {
  if ($('#sidebar').classList.contains('is-open') && !event.target.closest('#sidebar,#menu-button')) closeMenu();
  const link = event.target.closest('.document a'); if (!link) return;
  if (link.dataset.document) { event.preventDefault(); const container = link.closest('.document'); if (container === $('#project-document')) loadDocument(link.dataset.document, container, link.dataset.anchor); else { setView('document', false); changeURL({view: 'document', doc: link.dataset.document}); if (link.dataset.anchor) history.replaceState({}, '', `${location.pathname}${location.search}#${encodeURIComponent(link.dataset.anchor)}`); $('#reading-title').textContent = link.textContent; loadDocument(link.dataset.document, $('#reading-content'), link.dataset.anchor); } }
  else if (link.dataset.anchor !== undefined) { event.preventDefault(); scrollToAnchor(link.closest('.document'), link.dataset.anchor); }
});
document.addEventListener('keydown', event => { if (event.key === 'Escape') closeMenu(); if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !$('#project-dialog').open && state.view === 'projects' && !event.target.closest('input,textarea,select,[contenteditable]')) { event.preventDefault(); $('#project-search').focus(); } });
window.addEventListener('popstate', route);
window.addEventListener('storage', event => { if (event.key === 'cyberlab-progress') { const data = loadProgress(); progress.saved = data.saved; progress.completed = data.completed; updateProgress(); renderProjects(); if (state.current) updateCompleteButton(); } });

async function start() {
  try {
    const data = await api('/api/catalog'); state.projects = data.projects;
    $('#nav-count').textContent = data.counts.total; $('#stat-total').textContent = data.counts.total; $('#stat-source').textContent = data.counts.implemented;
    $$('[data-count]').forEach(node => { node.textContent = data.counts.levels[node.dataset.count]; });
    renderProjects(); updateProgress(); route(); drawNetwork();
  } catch (error) { showError('#global-error', error); $('#result-count').textContent = 'Biblioteka nuk u ngarkua. Rihape faqen.'; $('#project-grid').setAttribute('aria-busy', 'false'); }
}
start();
