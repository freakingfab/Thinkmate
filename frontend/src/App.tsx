/**
 * Route table for the app. Child-facing screens live at the root; parent
 * screens are namespaced under /parent. Screens themselves are fleshed out in
 * tasks 17 and 18 — this wires the placeholders so the app compiles and runs.
 */

import { Route, Routes } from "react-router-dom";

import {
  ChildHome,
  ManageChildren,
  NotFound,
  ParentDashboard,
  ParentLogin,
  ProblemPage,
  SuccessPage,
} from "@/pages";
import { routes } from "@/routes";

export function App() {
  return (
    <Routes>
      <Route path={routes.home} element={<ChildHome />} />
      <Route path={routes.problem} element={<ProblemPage />} />
      <Route path={routes.success} element={<SuccessPage />} />
      <Route path={routes.login} element={<ParentLogin />} />
      <Route path={routes.dashboard} element={<ParentDashboard />} />
      <Route path={routes.children} element={<ManageChildren />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
