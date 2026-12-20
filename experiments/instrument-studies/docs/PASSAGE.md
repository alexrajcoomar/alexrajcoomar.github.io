# Passage · The return journey

[Stack](../previews/passage-1440-dark.png) · [Section](../previews/section-390-light.png) · [Controller](../dist/passage/passage.js)

**Adopt the return path. Adapt the sheet metaphor. Medium effort for state, high for a cross-page transition system.**

The useful test of a spatial metaphor is whether a reader can go away, follow a lead and still locate the original evidence. The same sheet changes from a file in an ordered stack to a set of selectable bars. Its name, index, original URL and neighbouring marks give the reader several independent ways to find it again.

## Review route

From Sphere choose Audit and open Flagged in Hindsight. Library shows its place as the second of twelve. Unfold the document. Choose mark 11, the Sino-Forest example, and read the excerpt. Open the matching position on Meridian. Follow in Passage restores the exact listed heading. The original link goes directly to the published anchor. Use the browser's Back command for depth changes, or the labelled controls to reverse the journey. Search the Index to bypass the stack entirely.

## Mechanics and limits

- The unfiltered order is the home document payload plus the author. A role substitutes its ordered list. Each sheet uses the Atlas listing order within one document. Shared entries appear once under their listed document. Meridian additionally identifies all contributing owners. The stack is a catalogue of listed marks, so it cannot be used to recompute a document's word count.
- Canvas 2D draws transformed sheets with exponential spacing and limited neighbours. Camera depth interpolates the selected sheet's skew, size and orientation. Bar height follows square-root weight within that sheet, with a visible baseline even at zero. Compare peaks within one document. The absolute word total is printed separately. The reference strip at the bottom represents the current document position.
- The slider, step controls, keyboard, index and chart update one selection. Depth changes push a history entry, scrubbing replaces it. Mark indices in URLs start at zero. The screen counts from one. Reduced motion keeps the same state transitions without interpolation. Linked routes transfer document identity across all three studies. Meridian and Passage also exchange the listed mark ordinal. Sphere returns to document depth. Same-session handoff of arbitrary camera angles across different projections remains exploratory.
- The exporter searches from the matching heading to the next heading or intervening structural boundary. It retains the first qualifying static paragraph and shortens long text. 1,437 of 1,834 entries have previews. Other entries link to their source. The extracts can omit surrounding qualifications. The original remains authoritative. No article interior was changed. No new résumé or About shell was implemented.
- The excerpts cost about 118 KB gzipped. Keep them off the homepage. In production generate excerpts during the canonical harvest, key durable links by slug and fragment, and split by document. Retain the source anchor and neighbouring links in the DOM. Restore focus on return. The current animated stack can obscure earlier entries, and small canvas labels alone are insufficient. Keep the HTML title, index and slider. Avoid scroll capture and automatic page transitions.
