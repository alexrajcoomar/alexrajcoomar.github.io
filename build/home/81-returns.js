/* ---- In a team: the return on assets the two cases give. The two
   lines are printed faintly and the scroll draws both across together, so the
   eye sees one hold while the other falls. The figures at their ends stand at
   full ink all along. Both are across by the time the band's own top reaches
   the top of a laptop's window, where the plot stands a little under half way. ---- */
(function () {
  "use strict";
  var fig = document.querySelector(".vc-team .roa");
  if (!fig || !window.hand) return;
  window.hand.follow(fig.querySelector(".roa-plot"), { at: 0.5, from: 1.02, to: 0.62, set: function (p) { fig.style.setProperty("--p", window.hand.part(p, 0, 1).toFixed(3)); } });
})();
