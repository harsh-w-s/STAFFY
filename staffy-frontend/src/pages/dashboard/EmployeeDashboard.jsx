import { useEffect, useState } from "react";
import {
  ClipboardList,
  Clock,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";

import { getEmployeeDashboard } from "../../services/dashboardService";
import DashboardLayout from "../../layouts/DashboardLayout";
import StatisticCard from "../../components/dashboard/StatisticCard";
import DashboardSection from "../../components/dashboard/DashboardSection";
import StatusChart from "../../components/dashboard/StatusChart";
import UpcomingTasksTable from "../../components/dashboard/UpcomingTasksTable";
import OverdueTasksTable from "../../components/dashboard/OverdueTasksTable";
import DashboardSkeleton from "../../components/dashboard/DashboardSkeleton";

function EmployeeDashboard() {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDashboard();
  }, []);

  const fetchDashboard = async () => {
    try {
      const dashboardData = await getEmployeeDashboard();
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
          <h1 className="text-3xl font-bold text-gray-800">
            Employee Dashboard
          </h1>

          <p className="text-gray-500 mt-1">
            Track your assigned tasks and upcoming deadlines.
          </p>
        </div>

        {/* Statistics */}
        <div className="grid gap-6 sm:grid-cols-2 xl:grid-cols-2">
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

        {/* Upcoming Tasks */}
        <DashboardSection title="Upcoming Tasks">
          <UpcomingTasksTable tasks={dashboard.upcomingTasks?.content ?? []} />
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

export default EmployeeDashboard;
