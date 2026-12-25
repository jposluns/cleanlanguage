/* copy.js: copy-to-clipboard for prompt and command blocks.
   Markup: <pre id="X" class="hascopy"><button class="copy" type="button" data-copy="X" hidden>Copy</button>...</pre>
   Without this script the button stays hidden and the text stays selectable.
   From 1.17.3 (prepared as 1.17.1) each button's original label is saved once, before any copy, and a repeat copy restarts the
   3 s window, so a second copy within it restores the saved label and never leaves the button on "Copied".
   A failed copy restores the label and cancels the pending reset, so the button never reads "Copied" for a
   failure and the failure message stays until the next copy. A button's reset clears #copy-status only while
   its own message is the one shown, and the owner is a property of the status element itself, so a timer from
   one evaluation of this script cannot clear a message a later evaluation's button set. Each click takes a
   request id, kept on its button and (for the shared status line) on the status element, and a completion
   that is no longer its button's latest, or older than the message shown, changes nothing, so a slow older
   copy cannot overwrite the feedback of a newer one. The wired flag is a property of the live button object,
   never written into the markup, so a doubly evaluated script still wires each button once and one click
   makes one write attempt, and a page saved after the script has run still wires its buttons when it is
   opened again (an attribute in saved markup would leave them dead). The copied text is read from a
   clone of the target with every data-copy button removed, so a button's label is never part of the payload
   and never removes matching payload text. */
(function () {
  "use strict";
  if (!navigator.clipboard || !navigator.clipboard.writeText) { return; }
  var status = document.getElementById("copy-status");
  var buttons = document.querySelectorAll("button[data-copy]");
  Array.prototype.forEach.call(buttons, function (button) {
    var target = document.getElementById(button.getAttribute("data-copy"));
    if (!target) { return; }
    if (button.copyWired) { return; }
    button.copyWired = true;
    var label = button.textContent;
    var timer = null;
    button.hidden = false;
    button.addEventListener("click", function () {
      var clone = target.cloneNode(true);
      var extras = clone.querySelectorAll("button[data-copy]");
      Array.prototype.forEach.call(extras, function (b) { b.parentNode.removeChild(b); });
      var request = (button.copyRequest || 0) + 1;
      button.copyRequest = request;
      var stamp = 0;
      if (status) { stamp = (status.copyStamp || 0) + 1; status.copyStamp = stamp; }
      navigator.clipboard.writeText(clone.textContent.trim()).then(function () {
        if (button.copyRequest !== request) { return; }
        button.textContent = "Copied";
        if (status && (status.copyShown || 0) <= stamp) {
          status.copyShown = stamp;
          status.copyOwner = button;
          status.textContent = "Copied to the clipboard.";
        }
        if (timer) { clearTimeout(timer); }
        timer = setTimeout(function () { timer = null; button.textContent = label; if (status && status.copyOwner === button) { status.textContent = ""; status.copyOwner = null; } }, 3000);
      }, function () {
        if (button.copyRequest !== request) { return; }
        if (timer) { clearTimeout(timer); timer = null; }
        button.textContent = label;
        if (status && (status.copyShown || 0) <= stamp) {
          status.copyShown = stamp;
          status.copyOwner = button;
          status.textContent = "Copy failed. Select the text and copy it yourself.";
        }
      });
    });
  });
})();
