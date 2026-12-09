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
    function resetDisabledButtons() {
      document.querySelectorAll("form[data-loading-form] [type='submit']").forEach(function (btn) {
        btn.disabled = false;
        var spinner = btn.querySelector("[data-btn-spinner]");
        if (spinner) {
          spinner.classList.add("is-hidden");
        }
      });
    }

    window.addEventListener("pageshow", resetDisabledButtons);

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
        confirmBtn.disabled = true;
        confirmBtn.textContent = "Working...";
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
    var tabButtons = Array.prototype.slice.call(document.querySelectorAll("[data-studio-tab]"));
    var panes = document.querySelectorAll("[data-studio-pane]");
    if (!tabButtons.length || !panes.length) return;

    function activateTab(btn) {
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
    }

    tabButtons.forEach(function (btn, idx) {
      btn.addEventListener("click", function () {
        activateTab(btn);
      });
      btn.addEventListener("keydown", function (event) {
        var nextIdx = null;
        if (event.key === "ArrowRight") nextIdx = (idx + 1) % tabButtons.length;
        if (event.key === "ArrowLeft") nextIdx = (idx - 1 + tabButtons.length) % tabButtons.length;
        if (nextIdx !== null) {
          event.preventDefault();
          activateTab(tabButtons[nextIdx]);
          tabButtons[nextIdx].focus();
        }
      });
    });
  }

  function initAiStudio() {
    var root = document.getElementById("ai-studio-root");
    var triggerBtn = document.querySelector("[data-ai-run-trigger]");
    if (!root || !triggerBtn) return;

    var spinner = document.getElementById("ai-generate-spinner");
    var labelEl = document.getElementById("ai-generate-label");
    var feedbackEl = document.getElementById("ai-studio-feedback");
    var stageSummaryEl = document.getElementById("ai-workflow-stage-text");
    var versionSelect = document.getElementById("ai-plan-version-select");

    var runUrl = root.getAttribute("data-run-url");
    var runsUrl = root.getAttribute("data-runs-url");
    var plansUrl = root.getAttribute("data-plans-url");

    var roleStepMeta = {
      mastermind: { step: "Step 1", idle: "Maps priorities and milestones" },
      workhorse: { step: "Step 2", idle: "Builds schedule, estimates, and tasks" },
      devils_advocate: { step: "Step 3", idle: "Checks timing gaps and risks" }
    };

    function getCsrfToken() {
      var meta = document.querySelector('meta[name="csrf-token"]');
      return meta ? meta.getAttribute("content") : "";
    }

    function createEl(tag, className, text) {
      var el = document.createElement(tag);
      if (className) el.className = className;
      if (text !== undefined && text !== null) el.textContent = String(text);
      return el;
    }

    function showFeedback(message, isError) {
      if (!feedbackEl) return;
      feedbackEl.textContent = "";
      if (!message) {
        feedbackEl.classList.add("is-hidden");
        return;
      }
      var alertBox = createEl("div", "alert " + (isError ? "alert-error" : "alert-success"));
      alertBox.appendChild(createEl("span", "", message));
      feedbackEl.appendChild(alertBox);
      feedbackEl.classList.remove("is-hidden");
    }

    function setAgentBadge(role, statusText, variantClass, metaText) {
      var card = document.querySelector('[data-agent-card="' + role + '"]');
      var badge = document.querySelector('[data-agent-status="' + role + '"]');
      var meta = document.querySelector('[data-agent-meta="' + role + '"]');
      if (card) {
        card.classList.remove("is-running", "is-failed");
        if (variantClass === "badge-info") card.classList.add("is-running");
        if (variantClass === "badge-error") card.classList.add("is-failed");
      }
      if (badge) {
        badge.className = "badge " + variantClass;
        badge.textContent = statusText;
      }
      if (meta && metaText) {
        meta.textContent = metaText;
      }
    }

    function updateAgentCardsFromRun(run) {
      if (!run) return;
      var logsByRole = {};
      (run.logs || []).forEach(function (log) {
        logsByRole[log.agent_role] = log;
      });
      ["mastermind", "workhorse", "devils_advocate"].forEach(function (role) {
        var log = logsByRole[role];
        var stepInfo = roleStepMeta[role] || { step: "Step", idle: "" };
        if (!log) {
          setAgentBadge(
            role,
            run.status === "failed" ? "Skipped" : "Ready",
            "badge-neutral",
            run.status === "failed" ? stepInfo.step + " · Skipped after earlier issue" : stepInfo.step + " · " + stepInfo.idle
          );
          return;
        }
        var ok = log.status === "success";
        var durationText = log.latency_ms ? " in " + (log.latency_ms / 1000).toFixed(1) + "s" : "";
        setAgentBadge(
          role,
          ok ? "Completed" : "Needs Attention",
          ok ? "badge-success" : "badge-error",
          ok ? stepInfo.step + " completed" + durationText : stepInfo.step + " did not complete"
        );
      });
      if (stageSummaryEl) {
        if (run.status === "completed") {
          stageSummaryEl.textContent = "Your updated event plan is ready below.";
        } else if (run.status === "failed") {
          stageSummaryEl.textContent = "Plan generation paused early. Review the notice above and retry when ready.";
        } else {
          stageSummaryEl.textContent = "Preparing your tailored event plan...";
        }
      }
    }

    function renderPlan(plan) {
      if (!plan) return;
      var overviewPane = document.getElementById("ai-pane-overview");
      var schedulePane = document.getElementById("ai-pane-schedule");
      var budgetPane = document.getElementById("ai-pane-budget");
      var checklistPane = document.getElementById("ai-pane-checklist");
      var reviewPane = document.getElementById("ai-pane-review");

      if (overviewPane) {
        overviewPane.textContent = "";
        var grid = createEl("div", "ai-outputs-grid");
        var m = plan.mastermind_output || {};
        var w = plan.workhorse_output || {};
        var d = plan.devils_advocate_output || {};

        var mBox = createEl("div", "ai-output-box");
        mBox.appendChild(createEl("h4", "", "1. Strategy Overview"));
        mBox.appendChild(createEl("p", "", m.event_analysis || ""));
        mBox.appendChild(createEl("p", "", "Approach: " + (m.planning_strategy || "")));
        if (Array.isArray(m.assumptions) && m.assumptions.length) {
          mBox.appendChild(createEl("h5", "", "Key Assumptions"));
          var mList = document.createElement("ul");
          m.assumptions.forEach(function (a) { mList.appendChild(createEl("li", "", a)); });
          mBox.appendChild(mList);
        }

        var wBox = createEl("div", "ai-output-box");
        wBox.appendChild(createEl("h4", "", "2. Plan Summary"));
        wBox.appendChild(createEl("p", "", w.plan_summary || ""));
        var costP = createEl("p", "", "Estimated Total: " + (plan.currency || "USD") + " " + (plan.total_estimated_cost || "0.00") + " ");
        costP.appendChild(createEl("span", "badge badge-warning", "AI Estimate"));
        wBox.appendChild(costP);

        var dBox = createEl("div", "ai-output-box");
        dBox.appendChild(createEl("h4", "", "3. Feasibility Review"));
        dBox.appendChild(createEl("p", "", d.overall_assessment || ""));
        var statusP = createEl("p", "", "Review Status: ");
        statusP.appendChild(createEl("span", "badge badge-warning", String(d.review_status || "needs_revision").replace(/_/g, " ")));
        dBox.appendChild(statusP);

        grid.appendChild(mBox);
        grid.appendChild(wBox);
        grid.appendChild(dBox);
        overviewPane.appendChild(grid);
      }

      if (schedulePane) {
        schedulePane.textContent = "";
        var items = plan.schedule_items || [];
        if (!items.length) {
          var emptySched = createEl("div", "empty-state ai-empty-state");
          emptySched.appendChild(createEl("p", "", "No schedule blocks generated yet."));
          schedulePane.appendChild(emptySched);
        } else {
          var wrap = createEl("div", "ai-table-wrap");
          var table = createEl("table", "ai-table");
          var thead = document.createElement("thead");
          var headRow = document.createElement("tr");
          ["Offset", "Duration", "Activity", "Category", "Owner / Role", "Notes"].forEach(function (col) {
            headRow.appendChild(createEl("th", "", col));
          });
          thead.appendChild(headRow);
          table.appendChild(thead);
          var tbody = document.createElement("tbody");
          items.forEach(function (item) {
            var tr = document.createElement("tr");
            tr.appendChild(createEl("td", "", "+" + item.start_offset_minutes + "m"));
            tr.appendChild(createEl("td", "", item.duration_minutes + "m"));
            var tdTitle = document.createElement("td");
            tdTitle.appendChild(createEl("strong", "", item.title));
            tr.appendChild(tdTitle);
            tr.appendChild(createEl("td", "", item.category));
            tr.appendChild(createEl("td", "", item.assigned_role));
            tr.appendChild(createEl("td", "", item.notes || "—"));
            tbody.appendChild(tr);
          });
          table.appendChild(tbody);
          wrap.appendChild(table);
          schedulePane.appendChild(wrap);
        }
      }

      if (budgetPane) {
        budgetPane.textContent = "";
        var budgets = plan.budget_items || [];
        if (!budgets.length) {
          var emptyB = createEl("div", "empty-state ai-empty-state");
          emptyB.appendChild(createEl("p", "", "No budget breakdown generated yet."));
          budgetPane.appendChild(emptyB);
        } else {
          var bar = createEl("div", "ai-budget-total-bar");
          bar.appendChild(createEl("span", "", "Total AI-Estimated Allocation:"));
          bar.appendChild(createEl("strong", "", (plan.currency || "USD") + " " + (plan.total_estimated_cost || "0.00")));
          budgetPane.appendChild(bar);

          var bWrap = createEl("div", "ai-table-wrap");
          var bTable = createEl("table", "ai-table");
          var bHead = document.createElement("thead");
          var bHeadRow = document.createElement("tr");
          ["Category", "Estimated Amount", "Source", "Rationale"].forEach(function (col) {
            bHeadRow.appendChild(createEl("th", "", col));
          });
          bHead.appendChild(bHeadRow);
          bTable.appendChild(bHead);
          var bBody = document.createElement("tbody");
          budgets.forEach(function (b) {
            var tr = document.createElement("tr");
            var tdCat = document.createElement("td");
            tdCat.appendChild(createEl("strong", "", b.category));
            tr.appendChild(tdCat);
            tr.appendChild(createEl("td", "", (plan.currency || "USD") + " " + Number(b.estimated_amount || 0).toFixed(2)));
            var tdSrc = document.createElement("td");
            tdSrc.appendChild(createEl("span", "badge badge-warning", String(b.price_source || "ai_estimate").replace(/_/g, " ").toUpperCase()));
            tr.appendChild(tdSrc);
            tr.appendChild(createEl("td", "", b.rationale || ""));
            bBody.appendChild(tr);
          });
          bTable.appendChild(bBody);
          bWrap.appendChild(bTable);
          budgetPane.appendChild(bWrap);
        }
      }

      if (checklistPane) {
        checklistPane.textContent = "";
        var cGrid = createEl("div", "ai-outputs-grid");
        var tasks = plan.checklist_tasks || [];
        var resources = (plan.workhorse_output && plan.workhorse_output.resource_requirements) || [];

        var tBox = createEl("div", "ai-output-box");
        tBox.appendChild(createEl("h4", "", "Action Checklist (" + tasks.length + ")"));
        var tList = createEl("ul", "ai-checklist");
        tasks.forEach(function (t) {
          var li = document.createElement("li");
          var row = createEl("div", "ai-checklist-row");
          row.appendChild(createEl("strong", "", t.title));
          row.appendChild(createEl("span", "badge badge-info", String(t.priority || "medium").toUpperCase()));
          li.appendChild(row);
          li.appendChild(createEl("p", "ai-checklist-meta", t.category + " · Due " + t.due_days_before_event + "d before event · " + t.assigned_role));
          tList.appendChild(li);
        });
        tBox.appendChild(tList);

        var rBox = createEl("div", "ai-output-box");
        rBox.appendChild(createEl("h4", "", "Resource Requirements (" + resources.length + ")"));
        var rList = createEl("ul", "ai-checklist");
        resources.forEach(function (r) {
          var li = document.createElement("li");
          var row = createEl("div", "ai-checklist-row");
          row.appendChild(createEl("strong", "", r.name));
          row.appendChild(createEl("span", "badge badge-neutral", r.quantity + " " + r.unit));
          li.appendChild(row);
          li.appendChild(createEl("p", "ai-checklist-meta", r.category + (r.notes ? " · " + r.notes : "")));
          rList.appendChild(li);
        });
        rBox.appendChild(rList);

        cGrid.appendChild(tBox);
        cGrid.appendChild(rBox);
        checklistPane.appendChild(cGrid);
      }

      if (reviewPane) {
        reviewPane.textContent = "";
        var rev = plan.devils_advocate_output || {};
        var hdr = createEl("div", "ai-review-header");
        var pStatus = createEl("p", "", "Review Status: ");
        pStatus.appendChild(createEl("span", "badge badge-warning", String(rev.review_status || "needs_revision").replace(/_/g, " ")));
        hdr.appendChild(pStatus);
        hdr.appendChild(createEl("p", "", "Next Step: Confirm flagged capacity and vendor pricing items before final sign-off."));
        reviewPane.appendChild(hdr);

        var issues = plan.review_issues || [];
        if (issues.length) {
          var issueList = createEl("div", "ai-issue-list");
          issues.forEach(function (issue) {
            var card = createEl("article", "ai-issue-card");
            card.setAttribute("data-severity", issue.severity || "medium");
            var top = createEl("div", "ai-issue-top");
            top.appendChild(createEl("strong", "", issue.title));
            var sevClass = (issue.severity === "critical" || issue.severity === "high") ? "badge-error" : (issue.severity === "medium" ? "badge-warning" : "badge-neutral");
            top.appendChild(createEl("span", "badge " + sevClass, String(issue.severity || "").toUpperCase() + " · " + issue.category));
            card.appendChild(top);
            card.appendChild(createEl("p", "", issue.explanation));
            card.appendChild(createEl("p", "ai-issue-fix", "Suggested action: " + issue.recommended_correction));
            issueList.appendChild(card);
          });
          reviewPane.appendChild(issueList);
        } else {
          reviewPane.appendChild(createEl("p", "card-subtitle", "No issues flagged in this plan draft."));
        }
      }

      var schedTab = document.querySelector('[data-studio-tab="schedule"]');
      var budgetTab = document.querySelector('[data-studio-tab="budget"]');
      var reviewTab = document.querySelector('[data-studio-tab="review"]');
      if (schedTab) schedTab.textContent = "Schedule (" + (plan.schedule_items || []).length + ")";
      if (budgetTab) budgetTab.textContent = "Budget Estimates (" + (plan.budget_items || []).length + ")";
      if (reviewTab) reviewTab.textContent = "Review & Risks (" + (plan.review_issues || []).length + ")";
    }

    function refreshHistory() {
      if (!runsUrl) return;
      fetch(runsUrl, { headers: { "Accept": "application/json" } })
        .then(function (resp) { return resp.json(); })
        .then(function (payload) {
          var historyPane = document.getElementById("ai-pane-history");
          if (!historyPane || !payload || !payload.data) return;
          var runs = payload.data.runs || [];
          historyPane.textContent = "";
          if (!runs.length) {
            var emptyH = createEl("div", "empty-state ai-empty-state");
            emptyH.appendChild(createEl("p", "", "No execution history recorded yet for this event."));
            historyPane.appendChild(emptyH);
            return;
          }
          var list = createEl("div", "ai-history-list");
          runs.forEach(function (run) {
            var item = createEl("article", "ai-history-item");
            var head = createEl("div", "ai-history-head");
            var whenText = run.created_at ? new Date(run.created_at).toLocaleString() : "Recent";
            head.appendChild(createEl("strong", "", "Planning Attempt · " + whenText));
            var bClass = run.status === "completed" ? "badge-success" : (run.status === "failed" ? "badge-error" : "badge-info");
            var statusLabel = run.status === "completed" ? "Completed" : (run.status === "failed" ? "Incomplete" : "In Progress");
            head.appendChild(createEl("span", "badge " + bClass, statusLabel));
            item.appendChild(head);
            var msg = run.status === "completed"
              ? "Plan generated cleanly across all three planning steps."
              : (run.error_message || "Plan generation stopped early.");
            item.appendChild(createEl("p", "ai-checklist-meta", msg));
            list.appendChild(item);
          });
          historyPane.appendChild(list);
        })
        .catch(function () {});
    }

    function refreshVersionOptions(selectedPlanId) {
      if (!plansUrl) return;
      fetch(plansUrl, { headers: { "Accept": "application/json" } })
        .then(function (resp) { return resp.json(); })
        .then(function (payload) {
          if (!payload || !payload.data) return;
          var plans = payload.data.plans || [];
          if (!versionSelect && plans.length) {
            window.location.reload();
            return;
          }
          if (!versionSelect) return;
          versionSelect.textContent = "";
          plans.forEach(function (p) {
            var opt = document.createElement("option");
            opt.value = p.id;
            opt.setAttribute("data-plan-url", plansUrl + "/" + p.id);
            opt.textContent = "Version " + p.version_number + " — " + String(p.status).replace(/_/g, " ");
            if (p.id === selectedPlanId) opt.selected = true;
            versionSelect.appendChild(opt);
          });
        })
        .catch(function () {});
    }

    triggerBtn.addEventListener("click", function () {
      if (triggerBtn.disabled || !runUrl) return;

      triggerBtn.disabled = true;
      if (spinner) spinner.classList.remove("is-hidden");
      if (labelEl) labelEl.textContent = "Generating Your Event Plan...";
      showFeedback("", false);

      setAgentBadge("mastermind", "In Progress", "badge-info", "Step 1 · Mapping event strategy...");
      setAgentBadge("workhorse", "Waiting", "badge-neutral", "Step 2 · Ready to build plan");
      setAgentBadge("devils_advocate", "Waiting", "badge-neutral", "Step 3 · Ready to review risks");
      if (stageSummaryEl) stageSummaryEl.textContent = "Crafting your event strategy, schedule, budget, and risk review...";

      fetch(runUrl, {
        method: "POST",
        headers: {
          "Accept": "application/json",
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrfToken()
        },
        body: JSON.stringify({})
      })
        .then(function (resp) {
          return resp.json().then(function (body) {
            return { ok: resp.ok, status: resp.status, body: body };
          });
        })
        .then(function (res) {
          if (res.ok && res.body && res.body.data) {
            var run = res.body.data.run;
            var plan = res.body.data.plan;
            updateAgentCardsFromRun(run);
            renderPlan(plan);
            refreshHistory();
            if (plan) {
              refreshVersionOptions(plan.id);
              showFeedback("Agent Trio completed Draft Plan v" + plan.version_number + ". Please review Devil's Advocate findings below.", false);
            }
            if (labelEl) labelEl.textContent = "Refresh Event Plan";
          } else {
            var errObj = (res.body && res.body.error) || {};
            if (errObj.details && errObj.details.run) {
              updateAgentCardsFromRun(errObj.details.run);
            }
            refreshHistory();
            showFeedback(errObj.message || "We couldn't finish creating your plan right now. Please try again in a moment.", true);
            if (labelEl) labelEl.textContent = "Try Again";
          }
        })
        .catch(function () {
          showFeedback("Unable to reach the planning service. Please check your connection and try again.", true);
          if (labelEl) labelEl.textContent = "Try Again";
        })
        .finally(function () {
          triggerBtn.disabled = false;
          if (spinner) spinner.classList.add("is-hidden");
        });
    });

    if (versionSelect) {
      versionSelect.addEventListener("change", function () {
        var opt = versionSelect.options[versionSelect.selectedIndex];
        var planUrl = opt && opt.getAttribute("data-plan-url");
        if (!planUrl) return;
        fetch(planUrl, { headers: { "Accept": "application/json" } })
          .then(function (resp) { return resp.json(); })
          .then(function (payload) {
            if (payload && payload.data && payload.data.plan) {
              renderPlan(payload.data.plan);
            }
          })
          .catch(function () {});
      });
    }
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
    initAiStudio();
  });
})();
