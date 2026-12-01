// Auto fishing: walking and selling settings, this run's catch on the side.
import { h, card, row, toggle, switchEl, number, button, enter, animateNumber, toast, S } from '../app.js';

const el = {};

// The app refuses two of these at once (and shows a tk box): say it here instead of sending it.
// Listens in the capture phase on any box holding the switch, so the switch's own commit never runs.
export function oneOf(box, other, msg) {
  box.addEventListener('change', e => {
    if (!e.target.matches('.sw') || !e.target.checked || !S.settings[other]) return;
    e.stopPropagation();
    e.target.checked = false;
    toast(msg, 'bad', 5000);
  }, true);
  return box;
}

function stat(label, cls = '') {
  const dd = h('dd', { class: 'n ' + cls, text: '0' });
  return [h('div', {}, h('dt', { text: label }), dd), dd];
}

export default {
  render(root, head) {
    head.append(oneOf(h('label', { class: 'fish-on' }, 'On', switchEl('fish_on', 'Auto fishing')), 'eden_on',
      "Fishing and Eden can't run together. Turn off Eden detector first."));

    el.eden = h('p', { class: 'fish-note', hidden: true,
      text: 'The Eden detector is on, so fishing stays off. Turn it off in Merchants and Eden first.' });

    el.sellEvery = number('fish_sell', { width: 72, label: 'Sell every' });
    el.sellAmount = number('fish_sell_amount', { width: 72, label: 'Sell amount' });

    const walking = card({ title: 'Walking' },
      toggle('fish_vip', 'VIP', "Turn off if you don't own VIP"),
      row('Fishing buttons', 'Only needed if a click misses the bar or the shop', button('Calibrate', 'calibrate')));

    const selling = card({ title: 'Selling' },
      toggle('fish_full_check', 'Full bag check', 'Sells when the game says your bag is full'),
      el.everyRow = row('Sell every', 'Fish caught before selling and 0 turns it off (off with Full bag check)', el.sellEvery),
      toggle('fish_sell_all', 'Sell all', 'Sells every fish in your bag'),
      el.amountRow = row('Sell amount', 'Kinds of fish sold when Sell all is off', el.sellAmount));

    const [caught, c] = stat('Fish caught', 'big');
    const [perH, p] = stat('Per hour', 'big');
    const [points, pt] = stat('Fish points gained', 'big');
    const [sells, s] = stat('Sells');
    const [lost, l] = stat('Fish lost');
    Object.assign(el, { c, p, pt, s, l });
    el.empty = h('p', { class: 'empty', text: 'Numbers show up here once a run starts' });
    el.stats = h('dl', { class: 'fish-stats' }, caught, perH, points, h('div', { class: 'fish-pair' }, sells, lost));
    el.runMeta = h('span', { class: 'meta' });
    const run = card({ cls: 'pad fish-run' },
      h('h2', { class: 'h', style: 'margin:0 0 16px' }, 'This run', el.runMeta), el.empty, el.stats);

    el.cards = h('div', { class: 'fish-main' }, el.eden, walking, selling);
    root.append(h('div', { class: 'fish' }, el.cards, run));
  },

  tick(s) {
    const st = s.settings;
    el.sellEvery.disabled = !!st.fish_full_check;
    el.sellAmount.disabled = !!st.fish_sell_all;
    el.everyRow.classList.toggle('locked', !!st.fish_full_check);
    el.amountRow.classList.toggle('locked', !!st.fish_sell_all);
    el.cards.classList.toggle('off', !st.fish_on);
    const eden = !!st.eden_on && !st.fish_on;
    if (el.eden.hidden === eden) { el.eden.hidden = !eden; if (eden) enter(el.eden, -4); }

    const f = s.live.fishing;
    el.empty.hidden = !!f;
    el.stats.hidden = !f;
    el.runMeta.textContent = f ? (f.running ? 'Running' : 'Last run') : '';
    if (!f) return;
    animateNumber(el.c, f.caught);
    animateNumber(el.p, f.per_h, { format: n => n.toFixed(1) });
    if (f.reading) { el.pt._n = undefined; el.pt.textContent = 'Reading'; }
    else animateNumber(el.pt, f.points, { format: n => (n > 0 ? '+' : '') + Math.round(n).toLocaleString() });
    animateNumber(el.s, f.sells);
    animateNumber(el.l, f.lost);
  },
};
