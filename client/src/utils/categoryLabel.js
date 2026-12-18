/* The readable name of a product category, in one place.
 *
 * The twin carries the category's benchmark key ("Home"), not a phrase anybody
 * would write. The key has to stay a key - the benchmark tables are built on it
 * - so the name a person reads lives here beside it. Printed raw it told a
 * candle maker that what they sell is "Home".
 *
 * These ids must stay in step with s1_category's options in
 * server/app/questionnaire/catalog.py. A server test holds the two together,
 * because a key that drifts silently picks the wrong benchmarks.
 */

export const CATEGORY_OPTIONS = [
  { id: 'Apparel', label: 'Fashion & apparel' },
  { id: 'Beauty', label: 'Beauty & personal care' },
  { id: 'Food', label: 'Food & grocery' },
  { id: 'Electronics', label: 'Electronics & gadgets' },
  { id: 'Home', label: 'Home decor & furniture' },
  { id: 'Health', label: 'Health & wellness' },
  { id: 'Pet', label: 'Pet products' },
  { id: 'Handicrafts', label: 'Handmade & handicrafts' },
  { id: 'Digital', label: 'Digital products' },
  { id: 'Other', label: 'Other / not sure yet' },
];

/* Lower case, for the middle of a sentence: "...than a typical home decor &
   furniture store". "Other" and the internal catch-all both read as plain
   retail there, which is what a reader needs rather than the bucket's name. */
export const CATEGORY_LABELS = {
  ...Object.fromEntries(CATEGORY_OPTIONS.map(({ id, label }) => [id, label.toLowerCase()])),
  Other: 'general retail',
  General: 'general retail',
};

export function categoryLabel(key) {
  return CATEGORY_LABELS[key] || String(key || 'general retail').toLowerCase();
}

/* The same category where it starts a line or stands alone as a field's value. */
export function categoryName(key) {
  const found = CATEGORY_OPTIONS.find((c) => c.id === key);
  if (found) return found.label;
  const fallback = categoryLabel(key);
  return fallback.charAt(0).toUpperCase() + fallback.slice(1);
}
