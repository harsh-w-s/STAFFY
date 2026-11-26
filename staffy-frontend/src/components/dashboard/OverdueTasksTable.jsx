import { AlertTriangle } from "lucide-react";

function OverdueTasksTable({ tasks }) {
  if (!tasks || tasks.length === 0) {
    return (
      <div className="flex h-56 items-center justify-center text-gray-500">
        No overdue tasks 🎉
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full">
        <thead className="border-b border-gray-200">
          <tr>
            <th className="px-4 py-3 text-left text-sm font-semibold text-gray-600">
              Task
            </th>

            <th className="px-4 py-3 text-left text-sm font-semibold text-gray-600">
              Employee
            </th>

            <th className="px-4 py-3 text-left text-sm font-semibold text-gray-600">
              Deadline
            </th>

            <th className="px-4 py-3 text-center text-sm font-semibold text-gray-600">
              Days
            </th>

            <th className="px-4 py-3 text-center text-sm font-semibold text-gray-600">
              Status
            </th>
          </tr>
        </thead>

        <tbody>
          {tasks.map((task) => (
            <tr
              key={task.id}
              className="border-b border-gray-100 hover:bg-gray-50 transition"
            >
              <td className="px-4 py-4 font-medium text-gray-900">
                {task.title}
              </td>

              <td className="px-4 py-4 text-gray-700">
                {task.assignedEmployeeName}
              </td>

              <td className="px-4 py-4 text-gray-700">{task.deadline}</td>

              <td className="px-4 py-4 text-center">
                <span className="inline-flex items-center gap-1 rounded-full bg-red-100 px-3 py-1 text-sm font-semibold text-red-700">
                  <AlertTriangle size={14} />
                  {task.daysOverdue}
                </span>
              </td>

              <td className="px-4 py-4 text-center">
                <span className="inline-flex rounded-full bg-gray-100 px-3 py-1 text-xs font-semibold text-gray-700">
                  {task.status.replaceAll("_", " ")}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default OverdueTasksTable;
