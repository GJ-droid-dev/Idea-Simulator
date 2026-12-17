import React from 'react';
import { fmtMoney } from '../api';
import FieldHelp from './FieldHelp';

/**
 * Your figure, beside the category average it is being judged against.
 *
 * The understanding screen already says, in prose, that anything marked "we assumed
 * this" is a category average. It never showed the average itself, so a founder had
 * no way to see that their stated 600 order sat against a category that averages
 * 1,850, or that their returns were being modelled at the category's 14% when theirs
 * run at 4%. That gap is the most useful thing on the screen: it is where a forecast
 * is most likely to be wrong, and the founder is the only one who can say which
 * number is right.
 *
 * Rows where the figure IS the average are left out - comparing a number with itself
 * tells a founder nothing, and the chip above already says where it came from.
 */

// The twin carries the category's key ("Home"), while the question that set it
// offered a fuller name ("Home decor & furniture"). A founder selling candles
// who picked the nearest option is entitled to see which bucket that was, not a
// one-word version of it that reads like a claim about what they sell.
const CATEGORY_LABELS = {
  Apparel: 'fashion & apparel',
  Beauty: 'beauty & personal care',
  Food: 'food & grocery',
  Electronics: 'electronics & gadgets',
  Home: 'home decor & furniture',
  Health: 'health & wellness',
  Pet: 'pet products',
  Handicrafts: 'handmade & handicrafts',
  Digital: 'digital products',
  Other: 'general retail',
  General: 'general retail',
};

function categoryLabel(key) {
  return CATEGORY_LABELS[key] || String(key || 'general retail').toLowerCase();
}

const ROWS = [
  {
    key: 'average_order_value',
    label: 'A typical order is worth',
    money: true,
    help: 'What one customer pays in one order - the price on the label, GST included, before any discount. Not your cost, and not a month of sales.',
  },
  {
    key: 'customer_acquisition_cost',
    label: 'Marketing, to win one customer',
    money: true,
    help: 'Your whole ad spend for the month divided by the number of new customers it brought in. Someone who buys again next month costs nothing the second time.',
  },
  { key: 'monthly_visitors', label: 'Visitors a month', help: 'People who reach your store or page in a month, whether or not they buy.' },
  {
    key: 'site_conversion_rate',
    label: 'Visitors who actually buy',
    pct: true,
    help: 'Of everyone who reaches you, the share who place an order. Two in a hundred is 2%.',
  },
  {
    key: 'return_rate',
    label: 'Orders that come back',
    pct: true,
    help: 'Orders refused at the door or sent back after delivery. You pay shipping both ways on these, and only some of the stock can be sold again.',
  },
  {
    key: 'cogs_percentage',
    label: 'What the product itself costs, out of the price',
    pct: true,
    help: 'The landed cost of one unit - product, inbound freight and packaging - as a share of the price without GST. It leaves out ads, delivery to the customer and your monthly bills.',
  },
  {
    key: 'fixed_monthly_bills',
    label: 'Fixed bills a month',
    money: true,
    help: 'What you owe whether you sell nothing or sell out: rent, salaries, software, utilities.',
  },
  {
    key: 'daily_packing_limit',
    label: 'Orders you can pack a day',
    help: 'How many orders you can actually get out of the door in a day. It caps your month however much demand you have - it is not a forecast of orders.',
  },
  {
    key: 'repeat_order_share',
    label: 'Orders from a customer who already bought',
    pct: true,
    help: 'The share of a month\u2019s orders placed by someone who has bought before. You paid to win them once, so these orders carry no marketing cost.',
  },
];

// Below this, two figures are the same number for a founder's purposes.
const MEANINGFUL_GAP = 0.05;

function format(value, row, curr) {
  if (row.pct) return `${(value * 100).toFixed(1)}%`;
  if (row.money) return fmtMoney(value, curr);
  return Math.round(value).toLocaleString('en-IN');
}

export default function AssumptionsVsAverage({ twin, benchmark }) {
  // Not every figure is a ParameterValue. The plain floats - repeat share among
  // them - record whose they are in assumed_fields instead.
  const assumed = new Set(twin.assumed_fields || []);
  if (!benchmark || Object.keys(benchmark).length === 0) return null;
  const curr = twin.currency;

  const rows = ROWS.map((row) => {
    const param = twin[row.key];
    const mine = typeof param === 'object' && param !== null ? param.nominal : param;
    const avg = benchmark[row.key];
    if (typeof mine !== 'number' || typeof avg !== 'number' || avg === 0) return null;
    // A launch plan has no repeat base yet; comparing its 0 with a trading
    // category's average would read as a flaw rather than a fact about plans.
    if (row.key === 'repeat_order_share' && twin.mode === 'new_idea') return null;

    const gap = (mine - avg) / Math.abs(avg);
    if (Math.abs(gap) < MEANINGFUL_GAP) return null;

    return {
      ...row,
      mine: format(mine, row, curr),
      avg: format(avg, row, curr),
      gapPct: Math.round(Math.abs(gap) * 100),
      above: gap > 0,
      isYours:
        typeof param === 'object' && param !== null
          ? ['FOUNDER_ESTIMATE', 'ACTUAL_30D', 'IMPORTED_CSV'].includes(param.provenance)
          : !assumed.has(row.key),
    };
  }).filter(Boolean);

  if (rows.length === 0) return null;

  return (
    <section className="card ava-card" aria-label="Your figures against the category average">
      <h2 className="ava-title">
        Where you differ from a typical {categoryLabel(twin.category)} seller
      </h2>
      <p className="ava-note">
        These are the figures that set your forecast apart. If one of them is wrong, it
        matters more than anything else on this screen.
      </p>

      <table className="ava-table">
        <thead>
          <tr>
            <th scope="col">&nbsp;</th>
            <th scope="col">Yours</th>
            <th scope="col">Typical</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key}>
              <th scope="row">
                {row.label}
                <FieldHelp text={row.help} label={row.label} />
                {!row.isYours && (
                  <span className="ava-guess">
                    our guess
                    <FieldHelp
                      label="our guess"
                      text={`You have not given us this one, so the forecast is using the ${categoryLabel(
                        twin.category,
                      )} average from our 2024-25 benchmark set - the same figure in the Typical column. Give us yours and it stops being a guess.`}
                    />
                  </span>
                )}
              </th>
              <td className="ava-mine">{row.mine}</td>
              <td className="ava-avg">
                {row.avg}
                <span className={`ava-gap ${row.above ? 'ava-gap-up' : 'ava-gap-down'}`}>
                  {row.above ? '+' : '−'}{row.gapPct}%
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
