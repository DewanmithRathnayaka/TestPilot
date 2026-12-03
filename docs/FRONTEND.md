# TestPilot – Frontend Architecture (Day 15)

## 1. Overview
The TestPilot frontend is built with **React 18**, **TypeScript**, **Vite 6**, **React Router v7**, **Tailwind CSS v4**, and **Lucide React** icons.  
It follows a clean SaaS dashboard layout: dark navy sidebar (`#0f172a`), light grey content surface (`#f8fafc`), crisp white cards (`#ffffff`), and indigo primary accents (`#4f46e5`).

---

## 2. Folder Structure
```text
frontend/src/
├── components/
│   ├── common/
│   │   ├── Button.tsx          # Reusable primary/secondary/outline/danger button
│   │   ├── EmptyState.tsx      # Standardized empty-state card
│   │   ├── LoadingState.tsx    # Standardized spinner card
│   │   ├── PageHeader.tsx      # Page title, subtitle, and right-aligned actions
│   │   ├── StatCard.tsx        # Metric card with icon & subtitle
│   │   └── StatusBadge.tsx     # Semantic pill for execution & test outcomes
│   └── layout/
│       ├── AppLayout.tsx       # Responsive shell combining Sidebar, TopNavbar, and <Outlet />
│       ├── Sidebar.tsx         # Fixed desktop rail / mobile slide-over drawer
│       └── TopNavbar.tsx       # Sticky top bar with mobile menu toggle & user chip
├── data/                       # DAY 15 PLACEHOLDER MOCK DATA ONLY
│   ├── mockDashboard.ts
│   ├── mockProjects.ts
│   └── mockExecutions.ts
├── pages/
│   ├── DashboardPage.tsx       # Welcome banner, 4 StatCards, recent activity & state toggles
│   ├── ProjectsPage.tsx        # Searchable project cards with Analyze & View Details actions
│   ├── ExecutionsPage.tsx      # Execution history table with All/Passed/Failed/Timed out filters
│   ├── ExecutionDetailsPage.tsx# Summary metrics & per-test table with expandable tracebacks
│   ├── ReportsPage.tsx         # Report list with Day 15 PDF download placeholder
│   ├── SettingsPage.tsx        # User profile, theme preference, and logout placeholder
│   └── NotFoundPage.tsx        # 404 fallback route
├── routes/
│   └── AppRouter.tsx           # BrowserRouter route definitions
├── types/
│   └── index.ts                # TypeScript interfaces (Project, TestExecution, TestCaseResult, DashboardStats)
├── config.ts                   # Centralized FastAPI endpoint URLs (ready for Day 16)
├── App.tsx                     # Root component rendering <AppRouter />
├── index.css                   # Tailwind CSS v4 entrypoint
└── main.tsx                    # ReactDOM entrypoint
```

---

## 3. React Concepts Used
- **Functional Components & JSX** for declarative UI composition.
- **TypeScript Interfaces** (`Project`, `TestExecution`, `TestCaseResult`, `DashboardStats`) for compile-time safety.
- **`useState` & `useMemo`** for search filtering, status filtering, mobile drawer state, expandable tracebacks, and UI state toggles (`normal`, `loading`, `empty`, `error`).
- **React Router (`BrowserRouter`, `Routes`, `Route`, `NavLink`, `Outlet`, `useNavigate`, `useParams`)** for multi-page client-side navigation.
- **Responsive Tailwind CSS** (`sm:`, `md:`, `lg:`, `xl:`) supporting Desktop (`1440px`), Laptop (`1280px`), Tablet (`768px`), and Mobile (`375px`).

---

## 4. Mock Data vs. Day 16 Backend Integration
- **Currently using Mock Data (Day 15):** `DashboardPage`, `ProjectsPage`, `ExecutionsPage`, `ExecutionDetailsPage`, `ReportsPage`, and `SettingsPage` read from `src/data/mock*.ts`.
- **Day 16 Backend Integration Plan:** Connect JWT authentication (`/api/auth/*`), real project listing/upload/analysis (`/api/projects/*`), and live execution history (`/api/projects/{id}/executions*`) using `src/config.ts`.

---

## 5. How to Run the Frontend
```bash
cd frontend
npm install
npm run dev
```
Production build & type check:
```bash
cd frontend
npx tsc --noEmit
npm run build
```
