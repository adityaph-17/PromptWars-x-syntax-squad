/* ==========================================================================
   Agent Trio — Reusable UI Interactions (No external JS dependencies)
   ========================================================================== */

(function () {
  "use strict";

  function initPasswordToggles() {
    var toggleButtons = document.querySelectorAll("[data-password-toggle]");
    toggleButtons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var targetId = btn.getAttribute("data-password-toggle");
        if (!targetId) return;
        var input = document.getElementById(targetId);
        if (!input) return;

        var isHidden = input.getAttribute("type") === "password";
        input.setAttribute("type", isHidden ? "text" : "password");
        btn.setAttribute("aria-pressed", isHidden ? "true" : "false");
        btn.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");

        var showIcon = btn.querySelector("[data-icon-show]");
        var hideIcon = btn.querySelector("[data-icon-hide]");
        if (showIcon && hideIcon) {
          showIcon.classList.toggle("is-hidden", isHidden);
          hideIcon.classList.toggle("is-hidden", !isHidden);
        }

        input.focus({ preventScroll: true });
      });
    });
  }

  function initMobileNav() {
    var toggle = document.querySelector("[data-nav-toggle]");
    var nav = document.getElementById("primary-navigation");
    if (!toggle || !nav) return;

    toggle.addEventListener("click", function () {
      var expanded = toggle.getAttribute("aria-expanded") === "true";
      toggle.setAttribute("aria-expanded", expanded ? "false" : "true");
      nav.classList.toggle("is-open", !expanded);
    });

    nav.querySelectorAll("a.nav-link").forEach(function (link) {
      link.addEventListener("click", function () {
        if (nav.classList.contains("is-open")) {
          nav.classList.remove("is-open");
          toggle.setAttribute("aria-expanded", "false");
        }
      });
    });
  }

  function initAlertDismiss() {
    document.querySelectorAll("[data-alert-dismiss]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var alertEl = btn.closest("[data-alert]");
        if (alertEl) {
          alertEl.remove();
        }
      });
    });
  }

  function initLoadingForms() {
    document.querySelectorAll("form[data-loading-form]").forEach(function (form) {
      form.addEventListener("submit", function () {
        var submitBtn = form.querySelector("[type='submit']");
        if (!submitBtn) return;
        submitBtn.disabled = true;
        var spinner = submitBtn.querySelector("[data-btn-spinner]");
        if (spinner) {
          spinner.classList.remove("is-hidden");
        }
      });
    });
  }

  function initConfirmModal() {
    var backdrop = document.getElementById("confirm-modal");
    if (!backdrop) return;

    var titleEl = document.getElementById("confirm-modal-title");
    var bodyEl = document.getElementById("confirm-modal-body");
    var confirmBtn = document.getElementById("confirm-modal-accept");
    var cancelBtn = document.getElementById("confirm-modal-cancel");
    var pendingForm = null;
    var lastFocused = null;

    function closeModal() {
      backdrop.classList.add("is-hidden");
      pendingForm = null;
      if (lastFocused && typeof lastFocused.focus === "function") {
        lastFocused.focus();
      }
    }

    document.querySelectorAll("[data-confirm-trigger]").forEach(function (trigger) {
      trigger.addEventListener("click", function (event) {
        var form = trigger.closest("form");
        if (!form) return;
        event.preventDefault();
        lastFocused = trigger;
        pendingForm = form;
        titleEl.textContent = trigger.getAttribute("data-confirm-title") || "Confirm action";
        bodyEl.textContent =
          trigger.getAttribute("data-confirm-message") ||
          "Are you sure you want to proceed?";
        confirmBtn.textContent = trigger.getAttribute("data-confirm-label") || "Confirm";
        backdrop.classList.remove("is-hidden");
        cancelBtn.focus();
      });
    });

    confirmBtn.addEventListener("click", function () {
      if (pendingForm) {
        var formToSubmit = pendingForm;
        pendingForm = null;
        formToSubmit.submit();
      }
    });

    cancelBtn.addEventListener("click", closeModal);
    backdrop.addEventListener("click", function (event) {
      if (event.target === backdrop) {
        closeModal();
      }
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && !backdrop.classList.contains("is-hidden")) {
        closeModal();
      }
    });
  }

  function initScrollReveal() {
    var items = document.querySelectorAll("[data-reveal]");
    if (!items.length) return;

    var reducedMotion =
      window.matchMedia &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reducedMotion || typeof IntersectionObserver === "undefined") {
      items.forEach(function (el) {
        el.classList.add("is-revealed");
      });
      return;
    }

    document.documentElement.classList.add("js-reveal");
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-revealed");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.1 }
    );

    items.forEach(function (el) {
      observer.observe(el);
    });
  }

  function initMacosDock() {
    var dockItems = Array.prototype.slice.call(
      document.querySelectorAll("[data-dock-item]")
    );
    if (!dockItems.length) return;

    function clearNeighbors() {
      dockItems.forEach(function (el) {
        el.classList.remove("is-dock-hovered", "is-dock-neighbor");
      });
    }

    dockItems.forEach(function (item, index) {
      item.addEventListener("mouseenter", function () {
        clearNeighbors();
        item.classList.add("is-dock-hovered");
        if (dockItems[index - 1]) {
          dockItems[index - 1].classList.add("is-dock-neighbor");
        }
        if (dockItems[index + 1]) {
          dockItems[index + 1].classList.add("is-dock-neighbor");
        }
      });
      item.addEventListener("mouseleave", clearNeighbors);
    });
  }

  function initStudioTabs() {
    var tabButtons = document.querySelectorAll("[data-studio-tab]");
    var panes = document.querySelectorAll("[data-studio-pane]");
    if (!tabButtons.length || !panes.length) return;

    tabButtons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var target = btn.getAttribute("data-studio-tab");
        tabButtons.forEach(function (b) {
          var active = b === btn;
          b.classList.toggle("is-active", active);
          b.setAttribute("aria-selected", active ? "true" : "false");
        });
        panes.forEach(function (pane) {
          pane.classList.toggle(
            "is-active",
            pane.getAttribute("data-studio-pane") === target
          );
        });
      });
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initPasswordToggles();
    initMobileNav();
    initAlertDismiss();
    initLoadingForms();
    initConfirmModal();
    initScrollReveal();
    initMacosDock();
    initStudioTabs();
  });
})();
