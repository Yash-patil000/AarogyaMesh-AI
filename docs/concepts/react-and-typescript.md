# React 19 & TypeScript Concepts

## 1. What Are React 19 and TypeScript?
**React 19** is a declarative component library for building reactive user interfaces. **TypeScript** adds compile-time static typing (`tsc --noEmit`) over JavaScript.

## 2. Why Use Them Together in AarogyaMesh AI?
- Strict TypeScript interfaces in `frontend/src/types/api.ts` mirror FastAPI Pydantic v2 schemas field-for-field, catching contract mismatches at build time before runtime bugs occur.
- `React.lazy` and `Suspense` split route bundles so initial landing page loads stay fast.

## 3. How It Works
Components receive typed props (`FacilityOut`, `ResourceRequestOut`), render accessible JSX, and trigger state transitions via custom hooks (`useDashboardData`, `useTheme`).

## 4. Real-World Use Cases
- Healthcare command-center SPAs with strict API schema safety.
- Enterprise observability consoles and real-time operational dashboards.
