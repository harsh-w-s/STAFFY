import { Trophy } from "lucide-react";

function TopPerformersTable({ performers }) {
  if (!performers || performers.length === 0) {
    return (
      <div className="flex h-56 items-center justify-center text-gray-500">
        No performance data available.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full">
        <thead className="border-b border-gray-200">
          <tr>
            <th className="px-4 py-3 text-left text-sm font-semibold text-gray-600">
              Rank
            </th>

            <th className="px-4 py-3 text-left text-sm font-semibold text-gray-600">
              Employee
            </th>

            <th className="px-4 py-3 text-right text-sm font-semibold text-gray-600">
              Completed Tasks
            </th>
          </tr>
        </thead>

        <tbody>
          {performers.map((employee, index) => (
            <tr
              key={employee.employeeId}
              className="border-b border-gray-100 hover:bg-gray-50 transition"
            >
              <td className="px-4 py-4">
                <div className="flex items-center gap-2">
                  <Trophy
                    size={18}
                    className={
                      index === 0
                        ? "text-yellow-500"
                        : index === 1
                          ? "text-gray-400"
                          : index === 2
                            ? "text-amber-700"
                            : "text-gray-300"
                    }
                  />

                  <span className="font-medium text-gray-700">
                    #{index + 1}
                  </span>
                </div>
              </td>

              <td className="px-4 py-4 font-medium text-gray-900">
                {employee.employeeName}
              </td>

              <td className="px-4 py-4 text-right">
                <span className="inline-flex rounded-full bg-blue-100 px-3 py-1 text-sm font-semibold text-blue-700">
                  {employee.completedTasksInLast30Days}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default TopPerformersTable;
