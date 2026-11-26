import { Navigate } from "react-router-dom";
import { useContext } from "react";
import { AuthContext } from "../context/AuthContext";

import AdminDashboard from "./dashboard/AdminDashboard";
import ManagerDashboard from "./dashboard/ManagerDashboard";
import EmployeeDashboard from "./dashboard/EmployeeDashboard";
import DashboardSkeleton from "../components/dashboard/DashboardSkeleton";

function Dashboard() {
  const { user, loading } = useContext(AuthContext);

  if (loading) {
    return <DashboardSkeleton />;
  }

  if (!user) {
    return <Navigate to="/" replace />;
  }

  switch (user.role) {
    case "ADMIN":
      return <AdminDashboard />;

    case "MANAGER":
      return <ManagerDashboard />;

    case "EMPLOYEE":
      return <EmployeeDashboard />;

    default:
      return <Navigate to="/" replace />;
  }
}

export default Dashboard;
