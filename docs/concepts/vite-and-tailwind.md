# Vite 8 & Tailwind CSS v4 Concepts

## 1. What Are Vite and Tailwind CSS?
**Vite** is an ES-module dev server and production bundler delivering sub-second Hot Module Replacement (HMR). **Tailwind CSS v4** is a utility-first CSS engine integrated directly via `@tailwindcss/vite`.

## 2. Why Use Them Here?
- Rapid UI iteration for the 2-day GDG DevFest sprint without CSS specificity collisions.
- Built-in `@custom-variant dark` class-based dark mode and responsive grid breakpoints (`sm`, `md`, `lg`, `xl`).

## 3. How It Works
`vite.config.ts` registers `@vitejs/plugin-react` and `@tailwindcss/vite`, while `src/index.css` declares `@import "tailwindcss";` plus `@media (prefers-reduced-motion: reduce)` safeguards.

## 4. Real-World Use Cases
- Modern React/TypeScript SaaS dashboards and design systems.
- Static SPA bundles served behind Nginx or CDNs in containerized Stage-2 deployments.
