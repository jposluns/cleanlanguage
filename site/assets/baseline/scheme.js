/* scheme.js: the light and dark switch in the top bar (from 1.6.0).
   Load it on every page in <head>, before the stylesheets, with no defer or async, so that a stored choice
   applies before the first paint:  <script data-cfasync="false" src=".../scheme.js"></script>
   (data-cfasync="false", before src, keeps Cloudflare Rocket Loader from deferring it.)
   Markup, the last item of header.mast, after nav.nav:
     <button class="scheme" type="button" data-scheme-toggle aria-pressed="false" hidden>
       <svg class="moon" ...></svg><svg class="sun" ...></svg><span class="vh">Dark mode</span></button>
   The page follows the device setting (prefers-color-scheme) until the reader presses the switch; a press sets
   data-scheme="light" or "dark" on <html> and stores it in localStorage under "scheme". aria-pressed is "true"
   while dark mode is showing. Blocked storage is caught: the choice then lasts for the page only. Without this
   script the button keeps its hidden attribute, so no reader sees a switch that does nothing.
   From 1.18.0 it also closes the Install menu of a split install section (details.navmenu in header.mast,
   specification 7.40). The menu is a native disclosure and works without this script; wireMenus() adds closing:
   Escape closes an open menu and moves focus to its summary, a pointer press outside it closes it without moving
   focus, and focus leaving it closes it. It runs on DOMContentLoaded on its own, so a page without the switch
   still gets it, and it returns at once on a page with no menu. It closes a menu by removing the open attribute
   only.
   From 1.20.0 a page that shows dark prints in its light colours: while the browser prints, data-scheme is
   "light"; afterwards it is as before. The stored choice does not change. */
(function () {
  "use strict";
  var KEY = "scheme";
  var root = document.documentElement;

  function read() {
    try {
      var v = window.localStorage.getItem(KEY);
      return v === "light" || v === "dark" ? v : null;
    } catch (e) { return null; }
  }
  function write(v) {
    try { window.localStorage.setItem(KEY, v); } catch (e) { /* storage blocked: the choice lasts for this page */ }
  }

  var stored = read();
  if (stored) { root.setAttribute("data-scheme", stored); }
  var media = typeof window.matchMedia === "function" ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function isDark() {
    var forced = root.getAttribute("data-scheme");
    if (forced === "dark" || forced === "light") { return forced === "dark"; }
    return !!(media && media.matches);
  }

  var printing = false, before = null;
  window.addEventListener("beforeprint", function () {
    if (isDark()) { printing = true; before = root.getAttribute("data-scheme"); root.setAttribute("data-scheme", "light"); }
  });
  window.addEventListener("afterprint", function () {
    if (!printing) { return; }
    printing = false;
    if (before) { root.setAttribute("data-scheme", before); } else { root.removeAttribute("data-scheme"); }
  });

  function wire() {
    var buttons = document.querySelectorAll("[data-scheme-toggle]");
    if (!buttons.length) { return; }
    function sync() {
      var pressed = isDark() ? "true" : "false";
      Array.prototype.forEach.call(buttons, function (b) { b.setAttribute("aria-pressed", pressed); });
    }
    Array.prototype.forEach.call(buttons, function (b) {
      b.addEventListener("click", function () {
        var next = isDark() ? "light" : "dark";
        root.setAttribute("data-scheme", next);
        write(next);
        sync();
      });
      b.hidden = false;
    });
    if (media) {
      if (media.addEventListener) { media.addEventListener("change", sync); } else if (media.addListener) { media.addListener(sync); }
    }
    window.addEventListener("afterprint", sync); // after the listener above, which puts data-scheme back
    sync();
  }

  function wireMenus() {
    var menus = document.querySelectorAll("details.navmenu");
    if (!menus.length) { return; }
    function close(menu, refocus) {
      if (!menu.open) { return; }
      menu.removeAttribute("open");
      if (refocus) {
        var summary = menu.querySelector("summary");
        if (summary) { summary.focus(); }
      }
    }
    document.addEventListener("keydown", function (event) {
      if (event.key !== "Escape") { return; }
      Array.prototype.forEach.call(menus, function (menu) { close(menu, true); });
    });
    document.addEventListener("pointerdown", function (event) {
      Array.prototype.forEach.call(menus, function (menu) {
        if (!menu.contains(event.target)) { close(menu, false); }
      });
    });
    Array.prototype.forEach.call(menus, function (menu) {
      menu.addEventListener("focusout", function (event) {
        var next = event.relatedTarget;
        if (next && !menu.contains(next)) { close(menu, false); }
      });
    });
  }

  function start() { wire(); wireMenus(); }
  if (document.readyState === "loading") { document.addEventListener("DOMContentLoaded", start); } else { start(); }
})();
