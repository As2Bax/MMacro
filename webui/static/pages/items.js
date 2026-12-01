// Items and potions: SC + BR and the Biome Selector, potions popped per biome, crafting, Memory Match, Quest Board.
import { h, card, row, sub, toggle, switchEl, number, text, select, chips, when, dot, enter, enterList, roll, clock, toast, api, S, META } from '../app.js';
import { oneOf } from './fishing.js';

const el = {};
const open = new Set();            // pop biomes being edited
let info = { colours: {}, drives: {}, quest_hints: {}, luckies: 250 };
const pretty = (key, v) => (META.settings[key]?.choices || []).find(c => c[0] === v)?.[1] ?? v;
const colour = b => info.colours[b] || 'var(--muted)';

async function put(key, value) {
  try { await api.set(key, value); }
  catch (e) { toast(e.message[0].toUpperCase() + e.message.slice(1), 'bad', 5000); }
  drawPop(true);
  drawCraft();
  showSkips();
}

// ------------------------------------------------------------------ on a timer
function timerCard() {
  el.hold = chips('hold_biomes', { label: "Doesn't use in" });
  el.holdHint = h('span', { class: 'hp' });
  const holdRow = row("Doesn't use in", null, sub(el.hold));
  holdRow.querySelector('.t > span').after(el.holdHint);

  el.pick = select('selector_biome', { label: 'Biome' });
  el.pickDot = dot('var(--muted)');
  el.pickHint = h('span', { class: 'hp' });
  const pickRow = row('Biome', null, h('span', { class: 'pick' }, el.pickDot, el.pick));
  pickRow.querySelector('.t > span').after(el.pickHint);

  return card({ title: 'On a timer' },
    toggle('auto_items', 'Auto SC + BR', 'Uses one of each as it runs out'),
    when('auto_items', holdRow),
    toggle('selector_on', 'Auto Biome Selector', 'Every hour'),
    when('selector_on', pickRow));
}

// ------------------------------------------------------------------ auto pop
function popBlock(biome, items) {
  const names = Object.keys(items);
  const edit = open.has(biome);
  const setItems = next => put('pop_items', { ...S.settings.pop_items, [biome]: next });
  const head = h('div', { class: 'pr' },
    h('span', { class: 'pb-name' }, dot(colour(biome)), pretty('pop_items', biome)),
    h('span', { class: 'pt' }, names.length ? names.map((n, i) => [i ? ', ' : '', h('b', { text: n }), ' ',
      h('span', { class: 'n', text: '×' + items[n] })]) : 'No potions yet'),
    h('button', { class: 'b2 sm', type: 'button', 'aria-expanded': String(edit), text: edit ? 'Done' : 'Edit',
      onclick: () => { edit ? open.delete(biome) : open.add(biome); drawPop(true); } }));
  if (!edit) return h('div', { class: 'pb' }, head);

  const add = h('select', { class: 'in', 'aria-label': 'Add potion' }, h('option', { value: '', text: 'Add potion' }),
    (META.settings.pop_items?.items || []).filter(n => !(n in items)).map(n => h('option', { value: n, text: n })));
  add.addEventListener('change', () => add.value && setItems({ ...items, [add.value]: 1 }));
  const rows = names.map(n => {
    const amount = h('input', { class: 'in n', inputmode: 'numeric', value: items[n], 'aria-label': n + ' amount', style: 'width:64px' });
    amount.addEventListener('keydown', e => e.key === 'Enter' && amount.blur());
    amount.addEventListener('change', () => {
      const v = parseInt(amount.value, 10);
      if (!(v >= 1 && v <= 9999)) { amount.value = items[n]; toast('Amounts go from 1 to 9999', 'bad'); return; }
      setItems({ ...items, [n]: v });
    });
    return h('div', { class: 'pp' }, h('span', { text: n }), h('span', { class: 'mu', text: 'Amount' }), amount,
      h('button', { class: 'b2 sm x', type: 'button', 'aria-label': 'Remove ' + n, text: '✕',
        onclick: () => { const { [n]: _, ...rest } = items; setItems(rest); } }));
  });
  const body = h('div', { class: 'pe' }, rows, h('div', { class: 'pe-foot' }, add,
    h('button', { class: 'b2 sm', type: 'button', text: 'Remove biome', onclick: () => {
      const { [biome]: _, ...rest } = S.settings.pop_items;
      open.delete(biome);
      put('pop_items', rest);
    } })));
  return h('div', { class: 'pb open' }, head, body);
}

function drawPop(force) {
  const pop = S.settings.pop_items || {};
  if (!force && el.pop.contains(document.activeElement) && document.activeElement.matches('input')) return;
  const sig = JSON.stringify(pop) + [...open];
  if (!force && sig === el.pop._sig) return;
  el.pop._sig = sig;
  const had = new Map([...el.pop.children].map(c => [c._b, c]));
  const blocks = Object.entries(pop).map(([b, items]) => {
    const s = JSON.stringify(items) + open.has(b);
    const old = had.get(b);
    if (old && old._s === s) return old;
    const n = Object.assign(popBlock(b, items), { _b: b, _s: s });
    if (!old && el.pop._filled) enter(n, -6);
    else if (old && open.has(b) && !old.classList.contains('open')) enter(n.querySelector('.pe'), -4);
    return n;
  });
  el.pop._filled = true;
  el.pop.replaceChildren(...blocks);
  el.popEmpty.hidden = blocks.length > 0;
  const left = (META.settings.pop_items?.choices || []).filter(([b]) => !(b in pop));
  el.addBiome.replaceChildren(h('option', { value: '', text: 'Add a biome' }), ...left.map(([v, l]) => h('option', { value: v, text: l })));
  el.addBiome.disabled = !left.length;
}

function popCard() {
  el.pop = h('div', { class: 'pl' });
  el.popEmpty = h('p', { class: 'empty', text: 'No biomes yet. Add one and pick its potions' });
  el.addBiome = h('select', { class: 'in', 'aria-label': 'Add a biome' });
  el.addBiome.addEventListener('change', () => {
    const b = el.addBiome.value;
    if (!b) return;
    open.add(b);
    put('pop_items', { ...S.settings.pop_items, [b]: {} });
  });
  return card({ title: 'When a biome starts', cls: 'pop' },
    toggle('pop_on', 'Auto pop', 'Uses potions when a biome starts'),
    when('pop_on', el.pop, el.popEmpty, h('div', { class: 'pl-foot' }, el.addBiome)));
}

// ------------------------------------------------------------------ crafting
function craftCard() {
  const both = "Auto Heavenly Potion and Auto craft can't run together. Turn off %s first.";
  const hp = oneOf(toggle('craft_hp', 'Auto Heavenly Potion', ''), 'craft_on', both.replace('%s', 'Auto craft'));
  el.hpHint = h('span', { class: 'hp' });
  hp.querySelector('.t > span').after(el.hpHint);
  const auto = oneOf(toggle('craft_on', 'Auto craft', "Takes turns on these at Stella's cauldron: turns each one's Auto "
    + 'on for its turn, adds everything and crafts'), 'craft_hp', both.replace('%s', 'Auto Heavenly Potion'));

  el.craft = h('div', { class: 'cl' });
  el.addCraft = h('select', { class: 'in', 'aria-label': 'Add an item' });
  el.addCraft.addEventListener('change', () => el.addCraft.value && put('craft_names', [...S.settings.craft_names, el.addCraft.value]));
  return card({ title: 'Crafting' }, hp, auto,
    when('craft_on',
      row('Items', 'One turn each, in this order', sub(el.craft), el.addCraft),
      row('Each turn', 'Minutes on one item before the next', number('craft_every', { width: 72, label: 'Each turn' })),
      toggle('craft_readd', 'Add all after item crafted', "Goes back to add everything for an item as soon as it's "
        + 'crafted notification shows')));
}

function drawCraft() {
  const names = S.settings.craft_names || [];
  enterList(el.craft, names.length ? names : [null], n => n || '', n => n
    ? h('div', { class: 'ci' }, h('span', { text: n }), h('button', { class: 'b2 sm x', type: 'button', 'aria-label': 'Remove ' + n,
      text: '✕', onclick: () => put('craft_names', S.settings.craft_names.filter(x => x !== n)) }))
    : h('div', { class: 'empty', text: 'Nothing picked yet' }));
  const sig = names.join('|');
  if (el.addCraft._sig === sig) return;
  el.addCraft._sig = sig;
  const left = (META.settings.craft_names?.choices || []).filter(([v]) => !names.includes(v));
  el.addCraft.replaceChildren(h('option', { value: '', text: 'Add an item' }), ...left.map(([v, l]) => h('option', { value: v, text: l })));
  el.addCraft.disabled = !left.length;
}

// ------------------------------------------------------------------ chalice
function chaliceCard() {
  el.chPick = chips('chalice_biomes', { label: 'Biomes' });
  el.chList = h('div', { class: 'cb' });
  el.chSum = h('span', { class: 'hp' });
  el.chLeft = h('span', { class: 'n' });
  const now = row('Chalice boost', 'Biomes offered this hour, the total bonus and time left', sub(el.chList, el.chSum), el.chLeft);
  return card({ title: 'Grail' },
    toggle('chalice_on', 'Auto Chalice', "Offers the biome's item at the Grail when a picked biome starts. Every new "
      + 'biome joins the boost and the hour starts again'),
    when('chalice_on', row('Biomes', null, sub(el.chPick)), now));
}

export function chaliceLine(c, list, sum, left) {   // shared with the dashboard
  const on = c && c.active.length;
  enterList(list, on ? c.active : [null], b => b ? b.name : '', b => b
    ? h('span', { class: 'cbi' }, dot(b.colour), b.name) : h('span', { class: 'dim', text: 'Nothing yet: starts when a picked biome comes up' }));
  sum.textContent = on ? `+${c.luck}% luck, +${c.speed}% roll speed` : '';
  roll(left, on ? clock(c.left) : '');
}

// ------------------------------------------------------------------ memory match and quest board
function gameCard() {
  el.rewards = h('div', { class: 'rg', role: 'group', 'aria-label': 'Rewards to skip' });
  el.rewards.addEventListener('click', e => {
    const t = e.target.closest('.rt');
    if (!t) return;
    const skip = new Set(S.settings.memory_skip || []);
    skip.has(t.dataset.v) ? skip.delete(t.dataset.v) : skip.add(t.dataset.v);
    t.setAttribute('aria-pressed', String(skip.has(t.dataset.v)));
    put('memory_skip', [...skip].sort());
  });
  el.quests = h('div');
  el.qNext = h('span', { class: 'n' });
  return card({ title: 'Memory Match and Quest Board', cls: 'wide' },
    toggle('memory_on', 'Auto Memory Match', "Walks to the Memory Match stand when it's ready (every 12 hours) and plays "
      + 'every pair from memory'),
    when('memory_on', row('Rewards to skip', 'Click the useless ones. Every other reward is still matched; a skipped one '
      + 'is never paired on purpose', sub(el.rewards))),
    toggle('quest_on', 'Auto Quest Board', 'Auto claims and finishes quests. Toggle below'),
    when('quest_on', row('Next board visit', 'Also goes when the Quests dot shows or a quest is done', el.qNext), el.quests,
      toggle('quest_dismiss', 'Dismiss the rest', "Off: quests it won't do stay on the board and it pages past them"),
      row('Player Hunt aura', 'Put on in the public server; its skills are spammed',
        text('hunt_aura', { width: 200, label: 'Player Hunt aura' }))));
}

function buildQuests() {
  el.kinds = (META.settings.quest_kinds?.choices || []).map(([k, label]) => {
    const sw = h('input', { class: 'sw', type: 'checkbox', 'aria-label': label });
    sw._k = k;
    sw.addEventListener('change', () => {
      const now = new Set(S.settings.quest_kinds || []);
      sw.checked ? now.add(k) : now.delete(k);
      put('quest_kinds', META.settings.quest_kinds.choices.map(c => c[0]).filter(c => now.has(c)));
    });
    el.quests.append(row(label, info.quest_hints[k] || null, sw));
    return sw;
  });
}

async function buildRewards() {
  let list = [];
  try { list = await api.do('items.rewards'); } catch (e) { /* the page still works without pictures */ }
  el.rewards.replaceChildren(...list.map(r => h('button', { class: 'rt', type: 'button', 'data-v': r.name, 'aria-pressed': 'false', title: r.label },
    r.pic ? h('img', { src: r.pic, alt: '', width: 48, height: 48 }) : h('span', { class: 'rt-pic' }),
    h('span', { class: 'rt-name', text: r.label }), h('span', { class: 'rt-skip', text: 'Skipped' }))));
  showSkips();
}

function showSkips() {
  const skip = new Set(S.settings.memory_skip || []);
  for (const t of el.rewards.children) t.setAttribute('aria-pressed', String(skip.has(t.dataset.v)));
}

// ------------------------------------------------------------------ page
function decorate() {
  for (const b of [...el.hold.querySelectorAll('.ch'), ...el.chPick.querySelectorAll('.ch')])
    (b.querySelector('.dt') || b.insertBefore(dot(''), b.firstChild)).style.background = colour(b.dataset.v);
  el.hpHint.textContent = `Turns the recipe's Auto on at Stella's cauldron once, then buys ${info.luckies} Lucky Potions `
    + 'at Flarg after each one is crafted. Needs Auto fishing';
  el.pop._sig = null;
  drawPop(true);
}

export default {
  render(root) {
    root.classList.add('cols', 'items');
    root.append(timerCard(), popCard(), craftCard(), chaliceCard(), gameCard());
    decorate();
    api.do('items.info').then(r => { info = r; }).catch(() => {}).finally(() => { decorate(); buildQuests(); this.tick(S); });
    buildRewards();
  },

  tick(s) {
    const st = s.settings;
    el.holdHint.textContent = (st.hold_biomes || []).length ? 'Waits these out: no SC, BR or Biome Selector until they end'
      : 'Nothing, it rerolls in every biome';
    const pick = st.selector_biome;
    el.pickDot.style.background = colour(pick);
    el.pickHint.textContent = info.drives[pick] ? 'Uses the ' + info.drives[pick] : '';
    drawPop(false);
    drawCraft();
    showSkips();
    chaliceLine(s.live.chalice, el.chList, el.chSum, el.chLeft);
    const q = s.live.quest_next;
    el.qNext.textContent = q === false || q === undefined ? 'Soon after Start' : q === null ? 'On the Quests dot (slots full)'
      : q < 60 ? 'Going now' : `In ${Math.ceil(q / 60)} min`;
    for (const sw of el.kinds || []) if (sw !== document.activeElement) sw.checked = (st.quest_kinds || []).includes(sw._k);
  },
};
