/* Single Source of Truth: Ecosystem Navigation, Port Rewriter & Copy Helper
 * Edit ONLY in Personal/site/eco-nav.js and run:
 *   python3 Personal/site/sync_sites.py
 */
(function () {
  "use strict";

  var SITES = [
    { id: "portal", label: "hub", domain: "https://hub.gabrielfrigo.dev.br/", port: 8080 },
    { id: "env", label: "env", domain: "https://env.gabrielfrigo.dev.br/", port: 8081 },
    { id: "fnd", label: "fnd", domain: "https://fnd.gabrielfrigo.dev.br/", port: 8082 },
    { id: "lab", label: "lab", domain: "https://lab.gabrielfrigo.dev.br/", port: 8083 },
    { id: "edu", label: "edu", domain: "https://edu.gabrielfrigo.dev.br/", port: 8084 },
    { id: "vnt", label: "vnt", domain: "https://vnt.gabrielfrigo.dev.br/", port: 8085 },
    { id: "ctf", label: "ctf", domain: "https://ctf.gabrielfrigo.dev.br/", port: 8090 },
    { id: "flow", label: "flow", domain: "https://flow.gabrielfrigo.dev.br/", port: 8091 }
  ];

  var PORT_BY_ID = {};
  for (var i = 0; i < SITES.length; i++) {
    PORT_BY_ID[SITES[i].id] = SITES[i].port;
  }

  function isLocalPreview() {
    var h = window.location.hostname;
    return h === "127.0.0.1" || h === "localhost" || window.location.protocol === "file:";
  }

  function resolveHref(site) {
    return isLocalPreview() ? "http://127.0.0.1:" + site.port + "/" : site.domain;
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function safeHttpUrl(value, fallback) {
    var s = String(value || "").trim();
    return /^https?:\/\//i.test(s) ? s : fallback;
  }

  function renderEcoBar() {
    var mount = document.getElementById("eco-bar-mount");
    if (!mount) return;
    var active = document.body.getAttribute("data-site") || "";
    var linksHtml = SITES.map(function (s) {
      var cls = s.id === active ? ' class="is-active" aria-current="page"' : "";
      return (
        '<a data-eco="' + escapeHtml(s.id) +
        '" href="' + escapeHtml(resolveHref(s)) + '"' + cls + ">" +
        escapeHtml(s.label) + "</a>"
      );
    }).join("");
    mount.innerHTML =
      '<div class="eco-bar"><div class="eco-bar-inner">' +
      '<span class="eco-bar-brand">gabrielfrigo.dev.br</span>' +
      '<nav class="eco-bar-links" aria-label="Ecossistema">' + linksHtml + "</nav>" +
      "</div></div>";
  }

  function renderFooter() {
    var mount = document.getElementById("eco-footer-mount");
    if (!mount) return;
    var defaultRepo = "https://github.com/GabrielFrigo4";
    var repoUrl = escapeHtml(safeHttpUrl(document.body.getAttribute("data-repo"), defaultRepo));
    var repoLabel = escapeHtml(document.body.getAttribute("data-repo-label") || "github.com/GabrielFrigo4");
    var linksHtml = SITES.map(function (s) {
      return (
        '<a data-eco="' + escapeHtml(s.id) +
        '" href="' + escapeHtml(resolveHref(s)) + '">' +
        escapeHtml(s.label) + "</a>"
      );
    }).join("");
    mount.innerHTML =
      '<footer class="site-footer"><div class="site-footer-inner">' +
      '<span>Gabriel Frigo &middot; <a href="' + repoUrl + '">' + repoLabel + "</a></span>" +
      '<div class="footer-links">' + linksHtml + "</div>" +
      "</div></footer>";
  }

  function rewriteLocalLinks() {
    if (!isLocalPreview()) return;
    var anchors = document.querySelectorAll("a[data-eco]");
    for (var j = 0; j < anchors.length; j++) {
      var id = anchors[j].getAttribute("data-eco");
      if (id && PORT_BY_ID[id]) {
        anchors[j].setAttribute("href", "http://127.0.0.1:" + PORT_BY_ID[id] + "/");
      }
    }
  }

  function wireCopyButtons() {
    var btns = document.querySelectorAll("[data-copy]");
    for (var k = 0; k < btns.length; k++) {
      btns[k].addEventListener("click", function (ev) {
        var btn = ev.currentTarget;
        var targetId = btn.getAttribute("data-copy");
        var el = targetId ? document.getElementById(targetId) : null;
        var text = el ? el.textContent.trim() : btn.getAttribute("data-copy-text") || "";
        if (!text || !navigator.clipboard) return;
        navigator.clipboard.writeText(text).then(function () {
          var prev = btn.textContent;
          btn.textContent = "Copiado";
          setTimeout(function () { btn.textContent = prev; }, 1400);
        });
      });
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    renderEcoBar();
    renderFooter();
    rewriteLocalLinks();
    wireCopyButtons();
  });
})();
