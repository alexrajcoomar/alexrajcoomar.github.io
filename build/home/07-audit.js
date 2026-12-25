/* ---- the word "audit" in the headline: pressed, one figure of the page is
   followed back in four short lines, in the room the introduction stood in,
   so nothing under it moves. Changing a digit shows what the build says when
   it meets one. Without this script the word is a word. ---- */
(function () {
  "use strict";
  var word = document.querySelector(".intro .display em"), box = document.getElementById("aw"), room = document.querySelector(".aw-room");
  if (!word || !box || !room) return;
  var fig = box.querySelector(".aw-fig"), says = box.querySelector(".aw-says"), turn = box.querySelector(".aw-turn"), real = fig.textContent, first = turn.textContent;
  var btn = document.createElement("button");
  btn.type = "button"; btn.className = "aw-word"; btn.setAttribute("aria-expanded", "false"); btn.setAttribute("aria-controls", "aw");
  word.parentNode.insertBefore(btn, word); btn.appendChild(word);

  function change(on) {
    box.classList.toggle("broken", on);
    fig.textContent = on ? box.getAttribute("data-wrong") : real;
    says.textContent = on ? says.getAttribute("data-says") : "";
    turn.textContent = on ? turn.getAttribute("data-back") : first;
  }
  /* what is shown comes in over 180 thousandths of a second, and over 120 once
     the reader has seen it happen */
  var again = false;
  function open(on) {
    if (on) box.style.minHeight = room.offsetHeight + "px";
    btn.setAttribute("aria-expanded", String(on));
    box.hidden = !on; room.hidden = on;
    [box, room].forEach(function (e) { e.classList.add("aw-in"); e.classList.toggle("aw-quick", again); });
    again = true;
    change(false);
  }
  function shut() { open(false); btn.focus(); }
  btn.addEventListener("click", function () { open(box.hidden); });
  turn.addEventListener("click", function () { change(!box.classList.contains("broken")); });
  box.querySelector(".aw-shut").addEventListener("click", shut);
  addEventListener("keydown", function (e) { if (e.key === "Escape" && !box.hidden && !document.querySelector("dialog[open]")) shut(); });
})();
