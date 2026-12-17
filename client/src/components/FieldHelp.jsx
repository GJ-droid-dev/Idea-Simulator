import React, { useId, useState } from 'react';

/**
 * The "what is this figure?" mark that sits beside a field label.
 *
 * Only a handful of fields on these screens ever said what they meant, and the
 * ones that did said it in subtext under the label - which works until there are
 * nine of them on a screen and the explanations are longer than the numbers. A
 * founder reading "Of the price, the product costs 72%" has no way to know
 * whether that is the price before or after GST, or whether shipping is in it.
 *
 * Hover for a mouse, focus for a keyboard, and the text is tied to the control
 * with aria-describedby so a screen reader gets it too. It is a <button> rather
 * than an <abbr> or a bare icon because it has to be reachable by Tab.
 */
export default function FieldHelp({ text, label }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  if (!text) return null;

  return (
    <span className="fh">
      <button
        type="button"
        className="fh-mark"
        aria-label={label ? `What ${label} means` : 'What this means'}
        aria-expanded={open}
        aria-describedby={open ? id : undefined}
        onMouseEnter={() => setOpen(true)}
        onMouseLeave={() => setOpen(false)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        // Tapping is the only way in on a touch screen, where there is no hover.
        // It opens rather than toggles: with a mouse the hover has already opened
        // it, and a click that shut it again would feel like the thing dodging
        // the pointer. Moving away, tabbing away or Escape all close it.
        onClick={(e) => { e.preventDefault(); setOpen(true); }}
        onKeyDown={(e) => { if (e.key === 'Escape') setOpen(false); }}
      >
        i
      </button>
      {open && (
        <span className="fh-bubble" id={id} role="tooltip">
          {text}
        </span>
      )}
    </span>
  );
}
