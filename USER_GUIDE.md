# Agent Trio — End-User Guidebook

Welcome to **Agent Trio**. This handbook walks you step by step through creating your account, saving an event, generating a collaborative event plan, reading every section of your plan, and keeping your workspace organized.

> **Visual Note:** No screenshots are stored inside the repository yet; every button, field label, and tab name in this guide matches the live Agent Trio web pages directly.

---

## Table of Contents

1. [Introduction to Agent Trio](#1-introduction-to-agent-trio)
2. [How to Open and Register an Account](#2-how-to-open-and-register-an-account)
3. [How to Log In and Manage Your Account](#3-how-to-log-in-and-manage-your-account)
4. [How to Create a New Event](#4-how-to-create-a-new-event)
5. [How to Enter Event Requirements](#5-how-to-enter-event-requirements)
6. [How to Generate an AI Event Plan](#6-how-to-generate-an-ai-event-plan)
7. [Understanding the Three Planning Specialists](#7-understanding-the-three-planning-specialists)
8. [Understanding the Generated Event Overview](#8-understanding-the-generated-event-overview)
9. [Understanding Schedules and Timelines](#9-understanding-schedules-and-timelines)
10. [Understanding Estimated Budgets](#10-understanding-estimated-budgets)
11. [Understanding Checklists, Tasks, and Resources](#11-understanding-checklists-tasks-and-resources)
12. [How to Review and Manage Generated Plans](#12-how-to-review-and-manage-generated-plans)
13. [Using Other Available Features](#13-using-other-available-features)
14. [Common Errors and Troubleshooting](#14-common-errors-and-troubleshooting)
15. [Security and Account Safety Tips](#15-security-and-account-safety-tips)

---

## 1. Introduction to Agent Trio

Agent Trio helps you organize conferences, weddings, workshops, corporate retreats, galas, and private gatherings in one calm workspace.

Instead of giving you one generic list, Agent Trio turns your event details (date, venue location, guest count, budget, and notes) over to **three collaborative planning specialists**:
- **Mastermind** plans the overall strategy and priorities.
- **Workhorse** builds your day-of timeline, estimated budget, preparation checklist, and equipment list.
- **Devil's Advocate** reviews the draft to catch tight turnarounds, budget gaps, and unconfirmed assumptions.

---

## 2. How to Open and Register an Account

1. Open the Agent Trio website in your desktop or mobile browser.
2. On the homepage, click **Sign Up** in the top navigation bar or **Get Started** in the main banner (you can also go directly to `/register`).
3. Fill in the **Create your account** form:
   - **Full name:** Enter your display name (minimum 2 characters).
   - **Email address:** Enter a valid email address you control.
   - **Preferred timezone:** Choose your local timezone (such as `Asia/Kolkata`, `America/New_York`, or `UTC`). Your schedules and dates use this by default.
   - **Password:** Create a password with at least **8 characters**, including at least one **uppercase letter**, one **lowercase letter**, and one **number**.
   - **Confirm password:** Type the same password again. *(You can click the eye icon inside either password box to show or hide what you typed.)*
4. Click **Create account**.

**What happens next:** Your workspace opens immediately on the **Event Dashboard** (`/dashboard`) with a green `"Welcome to Agent Trio! Your account is ready."` banner.

---

## 3. How to Log In and Manage Your Account

### Signing In
1. Click **Login** in the top navigation bar (or visit `/login`).
2. Enter your **Email address** and **Password**.
3. Click **Sign in**.
   - **What happens next:** You are taken straight to your **Event Dashboard**.

### Updating Your Profile or Timezone
1. After signing in, click **Profile** in the top navigation bar (`/profile`).
2. Under **Account Profile**, update your **Full name** or **Preferred timezone**.
3. Click **Save profile changes**.
   - **What happens next:** A green `"Profile settings updated."` notice confirms the save.

### Changing Your Password
1. On the **Profile & Settings** page (`/profile`), scroll to **Security & Password**.
2. Enter your **Current password**, then enter and confirm your **New password**.
3. Click **Update password**.

### Signing Out
1. Click **Sign out** in the top navigation bar.
2. A confirmation window appears asking `"Are you sure you want to end your current session?"`.
3. Click **Sign out** to confirm (or **Cancel** to stay logged in).

---

## 4. How to Create a New Event

1. From your **Event Dashboard**, click **+ Create Event** (or **+ Create Your First Event** if your dashboard is empty).
2. The **Create New Event** page (`/events/new`) opens with the event details form.

---

## 5. How to Enter Event Requirements

Fill out the **New Event Details** form carefully—accurate inputs lead to much better plans:

| Field Label | Required? | What to Enter |
|---|---|---|
| **Event name** | Yes | Short, clear title (for example, `Annual Product Summit`). |
| **Event type** | Yes | Pick a category such as Conference, Workshop, Corporate, Wedding, Birthday, Gala, Meetup, Concert, or Other. |
| **Event timezone** | Yes | Select the timezone where the event will take place. |
| **Start date** | Yes | Pick the start date *(newly created events must start in the future)*. |
| **End date** | No | Optional end date for multi-day events; leave blank for single-day events. |
| **Location** | Yes | Venue name and city (for example, `Grand Ballroom, Pune`). |
| **Start time** | Yes | Event opening time (setup should fit inside this window). |
| **End time** | Conditional | Event closing time; must be after the start time. |
| **Or duration (minutes)** | Conditional | Used if **End time** is left blank (15 to 43,200 minutes). |
| **Expected guest count** | Yes | Estimated total attendees. |
| **Total budget** | Yes | Maximum planned budget (enter numbers up to 2 decimal places, such as `5000.00`). |
| **Currency code** | Yes | 3-letter currency code such as `USD`, `EUR`, `GBP`, or `INR` (suggestions appear as you type). |
| **Description & notes** | No | Event goals, meal expectations, AV needs, or special restrictions. |

Click **Create Event** to save.

**What happens next:** You land on the **Event Details & AI Planning Studio** page (`/events/<id>`).
- **Editing an event:** Click **Edit Event** on the event page (or **Edit** on a dashboard card), update any field—even for past events—and click **Save Changes**.
- **Deleting an event:** Click **Delete Event** (or **Delete** on a card), then confirm in the **Delete Event** pop-up dialog. Deleting permanently removes the event and its saved plan drafts.

---

## 6. How to Generate an AI Event Plan

1. Open any saved event by clicking **View Details** on your Dashboard.
2. Look at the green **AI Planning Studio** panel on the right side of the page.
3. Click **Generate Event Plan** (if you already generated a plan earlier, this button is labeled **Refresh Event Plan**).

**What happens next:**
- The button disables while planning is active and shows `"Generating Your Event Plan..."` with a spinner so duplicate clicks cannot interfere.
- Below the event overview, the three specialist cards update as the plan completes (this normally takes **15–45 seconds**; if external traffic pauses briefly, wait for the request to finish without refreshing the page).
- Once finished, a green banner confirms your new draft version is ready, and all six plan tabs below fill automatically.

---

## 7. Understanding the Three Planning Specialists

Inside the **Agent Trio Collaboration Studio** section, three numbered cards track the workflow:

1. **01 · Mastermind** *(Strategy lead & dependencies)*
   - Reviews your event goals, duration, guest count, and budget cap.
   - Maps out major work categories, target budget splits, and what depends on what.
2. **02 · Workhorse** *(Schedule, budget & checklist)*
   - Turns Mastermind's strategy into a minute-by-minute schedule, category budget estimates, advance preparation tasks, and equipment/staffing needs.
3. **03 · Devil's Advocate** *(Quality & risk reviewer)*
   - Audits the draft for budget mismatches, tight schedules, missing setup/teardown time, unrealistic per-person catering budgets, and unconfirmed assumptions.

Each card displays a status pill (**Ready**, **In Progress**, **Completed**, **Needs Attention**, or **Skipped**) and step completion timing (such as `Step 1 completed in 3.2s`).

---

## 8. Understanding the Generated Event Overview

Select the **Plan Overview** tab to see a three-column high-level summary:
1. **Strategy Overview:** Event analysis, planning approach, and **Key Assumptions** identified by Mastermind.
2. **Plan Summary:** Executive summary of the draft alongside **Estimated Total** tagged with an orange **AI Estimate** badge, plus **Planning Notes**.
3. **Feasibility Review:** Devil's Advocate's overall assessment and **Review Status** badge (`Needs Revision` or `Ready For Backend Validation`).

---

## 9. Understanding Schedules and Timelines

Click the **Schedule** tab to view chronological event-day activities:
- **Start Offset:** Minutes from the start of your event window (`+0m` means right when your event booking window begins).
- **Duration:** Length of that block in minutes (for example, `30m` setup before sessions start).
- **Activity & Category:** Name of the session or operational stage and its category.
- **Owner / Role:** Suggested team lead responsible for that block.
- **Notes:** Setup cues or operational reminders.

*Tip:* Built-in planning checks verify that schedule blocks do not overlap, fit inside your event's total duration, and include at least 15 minutes each for setup and teardown.

---

## 10. Understanding Estimated Budgets

Click the **Budget Estimates** tab to inspect cost allocations:
- The green bar at the top shows **Total Estimated Budget Allocation** in your event's currency.
- Each row shows **Category**, **Estimated Amount**, **Confidence** (**AI Estimate** badge), and **Basis** explaining how the figure was estimated.

> **Important:** Budget rows labeled **AI Estimate** are guidance numbers only—never confirmed supplier quotes. Always request real quotes from venues and caterers before signing contracts.

---

## 11. Understanding Checklists, Tasks, and Resources

Click the **Checklist & Resources** tab to view two side-by-side lists:
- **Preparation Checklist:** Pre-event action items with priority tags (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`), category, responsible role, and advance deadline (for example, `Due 30d before event`). These cover work done days or weeks *before* event day, separate from your event-day schedule.
- **Required Resources:** Physical equipment, rooms, or staffing items with exact quantities and units (for example, `4 units`, `3 devices`).

---

## 12. How to Review and Manage Generated Plans

### Checking Flagged Risks & Validation Findings
Click the **Review & Risks** tab:
- **Review Status:** Displays whether revisions or confirmations are needed before booking.
- **Severity Tags:**
  - **CRITICAL / HIGH** *(red border)* — Serious issues such as schedule overlaps, exceeding event duration, budget totals not matching your budget cap, unrealistic per-person catering amounts, short setup/teardown windows, or unverified venue capacity.
  - **MEDIUM / LOW** *(neutral/amber border)* — Reminders such as moving advance bookings earlier than event day or confirming unverified estimates.
- **Suggested action:** Practical steps under each finding explaining how to resolve it.
- **Items Still Needing Confirmation:** Open assumptions that still require real-world confirmation (for example, loading dock access or parking).

### Switching Between Plan Versions & Checking History
- **Plan Version selector:** Whenever you click **Refresh Event Plan**, Agent Trio saves a new numbered version (`Version 1`, `Version 2`, etc.) without erasing older drafts. Use the **Plan Version** dropdown in the studio toolbar to switch between saved versions anytime.
- **Draft History tab:** Shows each planning attempt (`Completed` or `Incomplete`) with its timestamp and status summary.

---

## 13. Using Other Available Features

- **Dashboard Currency Summaries:** If you organize events in different currencies (such as USD and INR), the **Budgets by Currency** box on `/dashboard` lists each currency total on its own line rather than mixing currencies together.
- **Public Homepage Preview:** On `/`, visitors can explore the interactive **Planning Studio** preview widget using the **Planning Trio**, **Sample Timeline**, and **Budget Split** tabs without creating an account.
- **Trust & Information Pages:** Accessible from the footer and navigation:
  - **Help & FAQ** (`/faq`)
  - **Product Roadmap** (`/roadmap`)
  - **Security & Trust** (`/security`)
  - **Terms & Conditions** (`/terms`), **Privacy Policy** (`/privacy`), and **Cookie Policy** (`/cookies`)

---

## 14. Common Errors and Troubleshooting

| What You See | Why It Happened | What to Do |
|---|---|---|
| `"The AI planning service is temporarily rate-limited."` | Too many planning requests ran within a single minute on the server's quota. | Wait 20–30 seconds and click **Try Again** (or **Refresh Event Plan**). |
| `"Your Groq API quota or daily limit has been reached."` *(or unavailable hint)* | The workspace's daily planning limit is exhausted or API keys are not configured. | Contact your workspace administrator to verify plan quota or credentials. |
| `"An AI planning run is already in progress for this event."` | Another planning request is already running for the same event. | Wait a moment for the active run to finish, then refresh the page. |
| `"Please try again"` / interrupted draft banner | External planner timed out or returned incomplete output. | Click **Try Again**; incomplete runs never overwrite your previous working plan version. |
| Validation error on **Start date** or **End time** | New events cannot start in the past, and **End time** must come after **Start time**. | Choose a future date for new events and verify AM/PM times or end dates. |
| `"Too many failed login attempts"` | Five unsuccessful login attempts happened briefly from your address. | Wait the countdown period shown in the error notice before trying again. |
| `"Page Not Found"` (`404`) | The URL doesn't exist, or the event belongs to a different user account. | Click **Return to Dashboard** to view events owned by your signed-in account. |

---

## 15. Security and Account Safety Tips

1. **Use a unique password:** Combine 8+ characters with uppercase, lowercase, and numbers; never reuse passwords from other websites.
2. **Sign out on shared devices:** Always click **Sign out** and confirm if using a shared laptop or public computer.
3. **Never rely on estimates alone:** All budget lines marked **AI Estimate** are planning approximations—confirm binding quotes and written venue fire/seating capacity before making payments.
4. **Keep event notes safe:** Avoid pasting sensitive banking numbers or private guest identity documents inside public event descriptions.
