(function () {
  "use strict";

  var nav = document.getElementById("nav");
  var toggle = document.getElementById("nav-toggle");
  var links = document.getElementById("nav-links");

  // Nav background on scroll
  function updateNav() {
    if (!nav) return;
    nav.classList.toggle("scrolled", window.scrollY > 24);
  }
  updateNav();
  window.addEventListener("scroll", updateNav, { passive: true });

  // Mobile menu
  function closeMenu() {
    if (!nav || !toggle) return;
    nav.classList.remove("open");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-label", "展开菜单");
  }

  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "收起菜单" : "展开菜单");
    });
  }

  if (links) {
    links.addEventListener("click", function (event) {
      if (event.target && event.target.closest("a")) closeMenu();
    });
  }

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") closeMenu();
  });

  document.addEventListener("click", function (event) {
    if (!nav || !nav.classList.contains("open")) return;
    if (event.target instanceof Node && !nav.contains(event.target)) closeMenu();
  });

  // Reveal on scroll
  var revealItems = document.querySelectorAll("[data-reveal]");
  if ("IntersectionObserver" in window && revealItems.length) {
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("in");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -40px 0px" }
    );
    revealItems.forEach(function (item, index) {
      item.style.transitionDelay = Math.min(index % 6, 5) * 45 + "ms";
      observer.observe(item);
    });
  } else {
    revealItems.forEach(function (item) {
      item.classList.add("in");
    });
  }

  // Copy WeChat ID
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      try {
        var ok = document.execCommand("copy");
        document.body.removeChild(area);
        if (ok) resolve();
        else reject(new Error("copy failed"));
      } catch (error) {
        document.body.removeChild(area);
        reject(error);
      }
    });
  }

  var copyBtn = document.getElementById("copy-wechat");
  if (copyBtn) {
    var copyLabel = copyBtn.querySelector("[data-copy-label]");
    var copyTimer;
    copyBtn.addEventListener("click", function () {
      copyText(copyBtn.getAttribute("data-copy") || "").then(function () {
        copyBtn.classList.add("copied");
        if (copyLabel) copyLabel.textContent = "已复制 ✓";
        window.clearTimeout(copyTimer);
        copyTimer = window.setTimeout(function () {
          copyBtn.classList.remove("copied");
          if (copyLabel) copyLabel.textContent = "复制微信号";
        }, 2200);
      }).catch(function () {
        if (copyLabel) copyLabel.textContent = "请手动复制";
      });
    });
  }

  // Lightbox
  var lightbox = document.getElementById("lightbox");
  var lightboxImg = document.getElementById("lightbox-img");
  var lightboxCaption = document.getElementById("lightbox-caption");
  var lightboxClose = document.getElementById("lightbox-close");

  if (lightbox && typeof lightbox.showModal === "function") {
    document.querySelectorAll(".shot-btn").forEach(function (button) {
      button.addEventListener("click", function () {
        var full = button.getAttribute("data-full");
        var caption = button.getAttribute("data-caption") || "";
        if (!full) return;
        lightboxImg.src = full;
        lightboxImg.alt = caption;
        lightboxCaption.textContent = caption;
        lightbox.showModal();
      });
    });

    function closeLightbox() {
      if (lightbox.open) lightbox.close();
    }

    if (lightboxClose) lightboxClose.addEventListener("click", closeLightbox);
    lightbox.addEventListener("click", function (event) {
      if (event.target === lightbox) closeLightbox();
    });
    lightbox.addEventListener("close", function () {
      lightboxImg.removeAttribute("src");
      lightboxImg.alt = "";
    });
  }
})();
