(function () {
  var KEY = "baba_theme";
  var html = document.documentElement;
  var btn = document.getElementById("theme-toggle");
  var iconSun = document.getElementById("icon-sun");
  var iconMoon = document.getElementById("icon-moon");

  function setCookie(name, value, days) {
    days = days || 365;
    var expires = new Date(Date.now() + days * 864e5).toUTCString();
    document.cookie = name + "=" + encodeURIComponent(value) + "; expires=" + expires + "; path=/; SameSite=Lax";
  }

  function apply(theme) {
    if (theme === "light" || theme === "auditor") {
      html.classList.remove("dark");
      if (iconSun) iconSun.classList.add("hidden");
      if (iconMoon) iconMoon.classList.remove("hidden");
    } else {
      html.classList.add("dark");
      if (iconSun) iconSun.classList.remove("hidden");
      if (iconMoon) iconMoon.classList.add("hidden");
    }
  }

  var cookieMatch = document.cookie.match(/(?:^|; )baba_theme=([^;]*)/);
  var saved = cookieMatch ? decodeURIComponent(cookieMatch[1]) : (localStorage.getItem(KEY) || "dark");
  apply(saved);

  if (btn) {
    btn.addEventListener("click", function () {
      var isDark = html.classList.contains("dark");
      var next = isDark ? "light" : "dark";
      localStorage.setItem(KEY, next);
      setCookie(KEY, next);
      apply(next);
    });
  }

  var l2Btn = document.getElementById("l2-toggle-header-btn");
  if (l2Btn && !document.getElementById("app-l2-ribbon")) {
    l2Btn.style.display = "none";
  }
})();

