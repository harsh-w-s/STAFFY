import { useEffect, useState } from "react";
import {
  Users,
  UserCheck,
  ClipboardList,
  Clock,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";

import { getAdminDashboard } from "../../services/dashboardService";
import DashboardLayout from "../../layouts/DashboardLayout";
import StatisticCard from "../../components/dashboard/StatisticCard";
import DashboardSection from "../../components/dashboard/DashboardSection";
import StatusChart from "../../components/dashboard/StatusChart";
import TopPerformersTable from "../../components/dashboard/TopPerformersTable";
import OverdueTasksTable from "../../components/dashboard/OverdueTasksTable";
import DashboardSkeleton from "../../components/dashboard/DashboardSkeleton";

function AdminDashboard() {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboard();
  }, []);

  const fetchDashboard = async () => {
    try {
      const dashboardData = await getAdminDashboard();
      setDashboard(dashboardData);
    } catch (error) {
      console.error("Failed to load dashboard:", error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <DashboardSkeleton />;
  }

  if (!dashboard) {
    return (
      <DashboardLayout>
        <div className="bg-white rounded-lg shadow p-8 text-center text-gray-600">
          Unable to load dashboard.
        </div>
      </DashboardLayout>
    );
  }

  const statusData = [
    {
      status: "Open",
      count: dashboard.openTasks,
    },
    {
      status: "In Progress",
      count: dashboard.inProgressTasks,
    },
    {
      status: "In Review",
      count: dashboard.inReviewTasks,
    },
    {
      status: "Resolved",
      count: dashboard.resolvedTasks,
    },
    {
      status: "Done",
      count: dashboard.doneTasks,
    },
  ];

  return (
    <DashboardLayout>
      <div className="space-y-8">
        {/* Header */}

        <div>
          <h1 className="text-3xl font-bold text-gray-800">Admin Dashboard</h1>

          <p className="text-gray-500 mt-1">
            Overview of employees, managers and organization tasks.
          </p>
        </div>

        {/* Statistics */}

        <div className="grid gap-6 sm:grid-cols-2 xl:grid-cols-3">
          <StatisticCard
            title="Total Employees"
            value={dashboard.totalEmployees}
            icon={Users}
            iconBg="bg-blue-100"
            iconColor="text-blue-600"
          />

          <StatisticCard
            title="Total Managers"
            value={dashboard.totalManagers}
            icon={UserCheck}
            iconBg="bg-purple-100"
            iconColor="text-purple-600"
          />

          <StatisticCard
            title="Total Tasks"
            value={dashboard.totalTasks}
            icon={ClipboardList}
            iconBg="bg-slate-100"
            iconColor="text-slate-700"
          />

          <StatisticCard
            title="Active Tasks"
            value={dashboard.activeTasks}
            icon={Clock}
            iconBg="bg-yellow-100"
            iconColor="text-yellow-600"
          />

          <StatisticCard
            title="Completed Tasks"
            value={dashboard.completedTasks}
            icon={CheckCircle2}
            iconBg="bg-green-100"
            iconColor="text-green-600"
          />

          <StatisticCard
            title="Overdue Tasks"
            value={dashboard.overdueTasks}
            icon={AlertTriangle}
            iconBg="bg-red-100"
            iconColor="text-red-600"
          />
        </div>

        {/* Status Chart */}

        <DashboardSection title="Task Status Distribution">
          <StatusChart data={statusData} />
        </DashboardSection>

        {/* Top Performers */}

        <DashboardSection title="Most Assigned Employees">
          <TopPerformersTable
            employees={dashboard.mostAssignedEmployees?.content ?? []}
          />
        </DashboardSection>

        {/* Overdue Tasks */}

        <DashboardSection title="Overdue Tasks">
          <OverdueTasksTable
            tasks={dashboard.overdueTasksList?.content ?? []}
          />
        </DashboardSection>
      </div>
    </DashboardLayout>
  );
}

export default AdminDashboard;
