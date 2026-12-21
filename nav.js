// Shared top bar for every page. Load right after <body>: <script src="nav.js"></script>
(function () {
  var pages = [
    ["index.html", "🏁 Home", "schedule, training, health, races"],
    ["index.html#dash", "📅 Schedule"],
    ["training.html", "🏃‍♀️ Training"],
    ["analysis.html", "📊 Health & analysis"],
    ["map.html", "🗺️ Map"],
    ["index.html#races", "🏅 Races"]
  ];
  var here = location.pathname.split("/").pop() || "index.html";
  var css = ".sitenav{position:sticky;top:0;z-index:1000;background:#2b8aa3;color:#fff;font:600 15px Inter,system-ui,sans-serif;" +
    "padding:9px max(5vw,16px);display:flex;gap:6px 20px;flex-wrap:wrap;align-items:center;box-shadow:0 1px 4px rgba(0,0,0,.15)}" +
    ".sitenav a{color:#fff;text-decoration:none;white-space:nowrap;padding:2px 0;border-bottom:2px solid transparent}" +
    ".sitenav a:hover{border-bottom-color:rgba(255,255,255,.6)}.sitenav a.on{border-bottom-color:#fff}" +
    ".sitenav .brand{font-family:'Barlow Condensed',Inter,sans-serif;font-size:19px;font-weight:800;margin-right:8px}" +
    "@media (max-width:560px){.sitenav{font-size:14px;gap:4px 12px}.sitenav .brand{display:none}}";
  var st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  var nav = document.createElement("nav"); nav.className = "sitenav"; nav.setAttribute("aria-label", "Site");
  var h = '<a class="brand" href="index.html">Marathons 2027–28</a>';
  pages.slice(1).forEach(function (p) {
    var on = p[0].split("#")[0] === here && !(here === "index.html" && p[0].indexOf("#races") > 0);
    h += '<a href="' + p[0] + '"' + (on ? ' class="on" aria-current="page"' : "") + ">" + p[1] + "</a>";
  });
  nav.innerHTML = h;
  document.body.insertBefore(nav, document.body.firstChild);
  document.documentElement.style.setProperty("--navh", nav.offsetHeight + "px");
})();
