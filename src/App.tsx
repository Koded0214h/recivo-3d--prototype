import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router";
import { Home } from "./pages/Home";

// Three.js is heavy, so it only loads once a job is opened.
const TradePage = lazy(() => import("./pages/TradePage"));

export function App() {
  return (
    <Suspense fallback={<p className="p-8 text-muted">Loading the job…</p>}>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/:slug" element={<TradePage />} />
      </Routes>
    </Suspense>
  );
}
