---
name: meridian-ui-design
description: >-
  Use this skill whenever designing, refactoring, or adding React + Tailwind CSS
  UI views and components in the Meridian Bank Employee Intranet frontend.
---

# Meridian Bank Intranet — UI/UX Design System

Follow this specification for all frontend work in `frontend/src/` so every view stays cohesive and matches the established corporate intranet look.

## 1. Brand, Tone & Audience

- **Brand**: **Meridian Bank** (subtitle: `Intranet`), using `frontend/public/logo.webp` (`h-11 w-11`, `44×44px`) in the top-left `h-16` sidebar header.
- **Audience**: Office and bank employees — **never developers**.
  - Use natural, everyday Polish business labels (*Strona główna*, *Poczta*, *Dysk*, *Kalendarz*, *Analiza plików*, *Centrum wiedzy*).
  - Never expose technical/infra jargon in employee-facing UI (no `Google SSO + MFA aktywne`, `API Online`, `pgvector`, `Vertex AI`, `SYS.01`, `OPERATOR // QUERY`).
  - Daily metrics must reflect office work (*Wiadomości*, *Spotkania dziś*, *Do zrobienia*, *Dni urlopu*, location/date) rather than technical telemetry.

## 2. Geometry & Visual Language

- **Sharp, unrounded tiles (`rounded-none`)**: Use `rounded-none` for all cards, panels, buttons, inputs, sidebar active states, badges, and calendar cells. Do not use `rounded-xl`, `rounded-2xl`, or pill-shaped buttons/tabs.
- **Surfaces & Borders**:
  - Main workspace canvas: `#F3F6FA` (light cool blue-grey, avoiding flat monotonous white).
  - Primary cards and panels: `#FFFFFF` with `border border-slate-200/80` and subtle `shadow-[0_1px_3px_rgba(15,23,42,0.06)]`.
  - Secondary / subtle inset surfaces: `#FAFBFD` or `#F0F6FF` for active selection.
- **Google Color Palette (used as disciplined accents)**:
  - Primary Blue: `#4285F4` / `#1A73E8` (active tabs, primary actions, links, calendar highlights)
  - Alert Red: `#EA4335` / `#C5221F` (urgent badges, anomalies, PDF icons, date badge header)
  - Warning Amber: `#FBBC05` / `#B06000` (attention states, announcement accent bars)
  - Success Green: `#34A853` / `#188038` (completed tasks, indexed status, Sheets/CSV icons)
- **Gradients**: Permitted only on the top hero banner (`/hero-bank.jpg` with light sky-blue overlay) and the single featured *Podsumowanie dnia* highlight card. Never apply colored gradients to regular data cards, tables, or anomaly panels.

## 3. Shell & Navigation

- **Left Sidebar (`Sidebar.tsx`)**: Fixed `w-56` white panel (`border-r border-slate-200/80`), `h-16` logo header, clean minimalist nav items with sharp left indicator (`border-l-2 border-l-[#4285F4] bg-[#E8F0FE]/70`). No heavy boxed footer cards.
- **Top Bar (`Topbar.tsx`)**: Fixed `h-16` white bar aligned with the sidebar header, borderless minimalist search input on the left, mail / notification / Google Apps 9-dot launcher (`GoogleIcons.tsx`) and employee name + square avatar on the right.

## 4. Module UX Patterns (Apply Across All Views)

Never redesign only the home screen — every module must share the same crisp corporate portal grammar:

1. **Strona główna (`DashboardView.tsx`)**:
   - Light corporate hero banner at the top (no redundant KPI row above the fold).
   - Asymmetric 3-column grid (`xl:grid-cols-12` → `6 + 3 + 3`):
     - Left (`6`): quick procedure search bar, compact Google Workspace app tiles (custom SVG icons), activity/notifications feed + recent documents.
     - Middle (`3`): next event spotlight card with overlapping date badge, office-focused *Podsumowanie dnia* highlight card, and announcements.
     - Right (`3`): *Szybki dostęp* link list, compact week calendar with upcoming meetings, and *Zadania na dziś*.
2. **Poczta (`GmailView.tsx`)**: Single unified white split-pane container with underline filter tabs (never pill buttons), priority dot indicator, clean reading pane with *Kluczowe ustalenia* left-accent block, and interactive task checklist.
3. **Dysk (`DriveView.tsx`)**: Top pinned documents strip with Google Docs/Sheets SVG icons + unified file table with underline category tabs and right metadata inspector.
4. **Kalendarz (`CalendarView.tsx`)**: Real monthly calendar grid (`grid-cols-7`, month navigation `<` / `>` and `Dziś`, clickable event bars directly inside day cells) + right panel with selected day events, meeting notes, and tasks.
5. **Analiza plików (`DocumentsView.tsx`)**: Compact top upload/export action bar (with drag & drop support) + main spreadsheet-style cleaned data table (`8` cols) + clean report & anomalies sidebar (`4` cols).
6. **Centrum wiedzy (`KnowledgeBaseView.tsx`)**: Search-first procedure portal (never a ChatGPT chat-bubble clone) — top search card, editorial answer cards with inline cited sources (`8` cols), and right procedure catalog + quick questions (`4` cols).

## 5. Strict Avoid List

- No dark terminal / hacker / console aesthetics.
- No ChatGPT-style floating chat bubbles or giant dashed "AI dropzone" boxes.
- No pill-shaped filter bars (`rounded-full` buttons) or generic identical white KPI cards.
- No "AI" buzzword labels in navigation or buttons.

## 6. Verification

After any UI change in `frontend/`, verify zero TypeScript and build errors:

```powershell
Set-Location frontend; npx tsc -b
```
