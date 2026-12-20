# Sphere · A compass for the work

[Desktop](../previews/sphere-1440-dark.png) · [Phone](../previews/sphere-390-light.png) · [Renderer](../dist/sphere.js)

**Adapt. Medium to high effort.** Keep the responsive globe and its recorded positions. Test the contours against a simpler grid before adopting them. The gold dial gives the eye a fixed reference during rotation. The tilted ring is a framing device and carries no evidence. Remove it first if users confuse it with a citation.

## Visitor experience

A visitor sees Alex's claim, programme, term and résumé immediately. Drag the sphere or use its arrow keys. A tap identifies a document, the number of marks listed with it, and its incoming and outgoing prose links. Enter selects the closest visible entry to the centre. Escape clears the lock. Follow the document into Passage or Meridian. The role selector highlights the matching documents, points the camera at the first title and replaces the list with the exact role order. The tiny bars beside titles follow the listed marks in order, with capped square-root height. They are a visual signature, unsuitable for comparing totals.

At 390 px the globe appears in the first viewport. The cost is that role selection sits low and the skills summary from staging is absent. For hiring, retain staging's skills and first three links in accessible HTML. Compare opening the Audit route by default on targeted applications with the unfiltered public landing. Keep Résumé a direct link.

## What is drawn

The exporter joins the rendered Atlas regions to home document records by URL. The 78 works plus one author have 1,834 listed positions. The build places geographic bands by section share, starts longitudes a golden angle apart, settles document caps and places marks on local spirals. Identical headings across documents can occupy one pooled position. The prototype normalizes the published three-decimal mark vectors and uses the four-decimal document centres. It does not rerun placement. Roles and prose edges come from the original reading lists and 103 directed links. Proximity alone says nothing about citations.

A yaw and pitch rotation followed by a constant in-plane roll gives orthographic screen coordinates and a front/back test. The angular scale is clockwise from screen north. Front lights use a capped square-root function of apportioned words plus a minimum size and a depth factor. Document centres are gold. A selected document draws incident violet curves, dashed where an endpoint is behind the globe. The curve shape is illustrative. Direction is counted in the inspector. Coincident reciprocal links can appear as one line. This experiment treats tools as surface entries. Restore the original raised tool distinction in production.

The contours use an equirectangular grid of 260 × 130 cells. At each sample the contribution of each nearby unit vector is exp(−110q) + 1.5 exp(−720q), where q is one minus their dot product. The calculation uses a bounded neighbourhood and truncates q at 0.048. Integer contours of 2.95 times the square root of the sum are linearly interpolated along cell edges. The result shows approximate local concentrations, with neither topographic height nor a calibrated density scale. Meridian uses a separate, normalized field. A heading can sit inside another document's cluster.

## Engineering judgment

The globe is still at rest. It coalesces input frames, drops alternate contours during motion on small canvases, caps rendering at 2× and snaps camera changes for reduced motion. Labels withdraw during movement. On a phone, the outer gutters allow scrolling past the gesture surface. Dense points can be difficult to hit. Passage and the list are the precision alternatives.

The heaviest first-use cost is the synchronous contour grid. In a local two-run diagnostic the setup took approximately 132 and 221 ms. Move scalar sampling to build time or load an enhanced layer after the basic sphere has painted. Keep the original geometry and role links available immediately. Avoid using those diagnostic times as handset predictions. The editorial serif and brass selection colour depart from staging's Swiss face. Preserve the existing semantic link colours and contrast checks in any production integration.
