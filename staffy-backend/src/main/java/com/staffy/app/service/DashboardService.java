package com.staffy.app.service;

import com.staffy.app.dto.*;
import com.staffy.app.model.Role;
import com.staffy.app.model.TaskStatus;
import com.staffy.app.repository.TaskRepository;
import com.staffy.app.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;

import java.time.LocalDate;
import java.time.temporal.ChronoUnit;

@Service
@RequiredArgsConstructor
public class DashboardService {

  private final TaskRepository taskRepository;
  private final UserRepository userRepository;

  // STATS FOR ADMIN
  public AdminDashboardResponse statsForAdmin() {
    Long totalEmployees = userRepository.countByRole(Role.EMPLOYEE);

    Long totalManagers = userRepository.countByRole(Role.MANAGER);

    Long totalTasks = taskRepository.count();

    Long activeTasks = taskRepository.countByStatusNot(TaskStatus.DONE);

    Long completedTasks = taskRepository.countByStatus(TaskStatus.DONE);

    Long overdueTasks =
        taskRepository.countByDeadlineBeforeAndStatusNot(LocalDate.now(), TaskStatus.DONE);

    Long openTasks = taskRepository.countByStatus(TaskStatus.OPEN);

    Long inProgressTasks = taskRepository.countByStatus(TaskStatus.IN_PROGRESS);

    Long inReviewTasks = taskRepository.countByStatus(TaskStatus.IN_REVIEW);

    Long resolvedTasks = taskRepository.countByStatus(TaskStatus.RESOLVED);

    Long doneTasks = taskRepository.countByStatus(TaskStatus.DONE);

//    List<TaskStatus> activeStatuses =
//        List.of(TaskStatus.OPEN, TaskStatus.IN_PROGRESS, TaskStatus.IN_REVIEW);

    LocalDate todayDate = LocalDate.now();

    LocalDate date30DaysBefore = todayDate.minusDays(30);

    Page<TopPerformerResponse> mostAssignedEmployeesResponses =
        taskRepository.findTopEmployeesByCompletedTasksSince(date30DaysBefore, PageRequest.of(0, 5));

    Page<OverdueTaskResponse> overdueTasksList =
        taskRepository.findOverdueTasks(
            todayDate, TaskStatus.DONE, PageRequest.of(0, 5));

    overdueTasksList.forEach(task -> task.setDaysOverdue(ChronoUnit.DAYS.between(task.getDeadline(), todayDate)));

    AdminDashboardResponse response = new AdminDashboardResponse();
    response.setTotalEmployees(totalEmployees);
    response.setTotalManagers(totalManagers);
    response.setTotalTasks(totalTasks);
    response.setActiveTasks(activeTasks);
    response.setCompletedTasks(completedTasks);
    response.setOverdueTasks(overdueTasks);
    response.setOpenTasks(openTasks);
    response.setInProgressTasks(inProgressTasks);
    response.setInReviewTasks(inReviewTasks);
    response.setResolvedTasks(resolvedTasks);
    response.setDoneTasks(doneTasks);
    response.setMostAssignedEmployees(mostAssignedEmployeesResponses);
    response.setOverdueTasksList(overdueTasksList);

    return response;
  }

  public ManagerDashboardResponse statsForManager(Long managerId) {

    Long totalTeamMembers = userRepository.countByManager_Id(managerId);

    Long totalTasks = taskRepository.countByAssignedEmployee_Manager_Id(managerId);

    Long activeTasks =
            taskRepository.countByAssignedEmployee_Manager_IdAndStatusNot(
                    managerId,
                    TaskStatus.DONE);

    Long completedTasks =
            taskRepository.countByAssignedEmployee_Manager_IdAndStatus(
                    managerId,
                    TaskStatus.DONE);

    Long overdueTasks =
            taskRepository.countByAssignedEmployee_Manager_IdAndDeadlineBeforeAndStatusNot(
                    managerId,
                    LocalDate.now(),
                    TaskStatus.DONE);

    Long openTasks =
            taskRepository.countByAssignedEmployee_Manager_IdAndStatus(
                    managerId,
                    TaskStatus.OPEN);

    Long inProgressTasks =
            taskRepository.countByAssignedEmployee_Manager_IdAndStatus(
                    managerId,
                    TaskStatus.IN_PROGRESS);

    Long inReviewTasks =
            taskRepository.countByAssignedEmployee_Manager_IdAndStatus(
                    managerId,
                    TaskStatus.IN_REVIEW);

    Long resolvedTasks =
            taskRepository.countByAssignedEmployee_Manager_IdAndStatus(
                    managerId,
                    TaskStatus.RESOLVED);

    Long doneTasks =
            taskRepository.countByAssignedEmployee_Manager_IdAndStatus(
                    managerId,
                    TaskStatus.DONE);

    LocalDate today = LocalDate.now();
    LocalDate thirtyDaysAgo = today.minusDays(30);

    Page<TopPerformerResponse> topPerformers =
            taskRepository.findTopPerformersByManager(
                    managerId,
                    thirtyDaysAgo,
                    PageRequest.of(0, 5));

    Page<OverdueTaskResponse> overdueTasksList =
            taskRepository.findOverdueTasksByManager(
                    managerId,
                    today,
                    TaskStatus.DONE,
                    PageRequest.of(0, 5));

    overdueTasksList.forEach(task ->
            task.setDaysOverdue(
                    ChronoUnit.DAYS.between(task.getDeadline(), today)
            )
    );

    ManagerDashboardResponse response = new ManagerDashboardResponse();

    response.setTotalTeamMembers(totalTeamMembers);
    response.setTotalTasks(totalTasks);
    response.setActiveTasks(activeTasks);
    response.setCompletedTasks(completedTasks);
    response.setOverdueTasks(overdueTasks);
    response.setOpenTasks(openTasks);
    response.setInProgressTasks(inProgressTasks);
    response.setInReviewTasks(inReviewTasks);
    response.setResolvedTasks(resolvedTasks);
    response.setDoneTasks(doneTasks);
    response.setTopPerformers(topPerformers);
    response.setOverdueTasksList(overdueTasksList);

    return response;
  }

  public EmployeeDashboardResponse statsForEmployee(Long employeeId) {

    Long totalTasks = taskRepository.countByAssignedEmployeeId(employeeId);

    Long activeTasks =
            taskRepository.countByAssignedEmployeeIdAndStatusNot(
                    employeeId,
                    TaskStatus.DONE);

    Long completedTasks =
            taskRepository.countByAssignedEmployeeIdAndStatus(
                    employeeId,
                    TaskStatus.DONE);

    Long overdueTasks =
            taskRepository.countByAssignedEmployeeIdAndDeadlineBeforeAndStatusNot(
                    employeeId,
                    LocalDate.now(),
                    TaskStatus.DONE);

    Long openTasks =
            taskRepository.countByAssignedEmployeeIdAndStatus(
                    employeeId,
                    TaskStatus.OPEN);

    Long inProgressTasks =
            taskRepository.countByAssignedEmployeeIdAndStatus(
                    employeeId,
                    TaskStatus.IN_PROGRESS);

    Long inReviewTasks =
            taskRepository.countByAssignedEmployeeIdAndStatus(
                    employeeId,
                    TaskStatus.IN_REVIEW);

    Long resolvedTasks =
            taskRepository.countByAssignedEmployeeIdAndStatus(
                    employeeId,
                    TaskStatus.RESOLVED);

    Long doneTasks =
            taskRepository.countByAssignedEmployeeIdAndStatus(
                    employeeId,
                    TaskStatus.DONE);

    LocalDate today = LocalDate.now();

    Page<OverdueTaskResponse> overdueTasksList =
            taskRepository.findOverdueTasksByEmployee(
                    employeeId,
                    today,
                    TaskStatus.DONE,
                    PageRequest.of(0, 5));

    overdueTasksList.forEach(task ->
            task.setDaysOverdue(
                    ChronoUnit.DAYS.between(task.getDeadline(), today)
            )
    );

    Page<EmployeeTaskResponse> upcomingTasks =
            taskRepository.findUpcomingTasksByEmployee(
                    employeeId,
                    TaskStatus.DONE,
                    PageRequest.of(0, 5));

    EmployeeDashboardResponse response = new EmployeeDashboardResponse();

    response.setTotalTasks(totalTasks);
    response.setActiveTasks(activeTasks);
    response.setCompletedTasks(completedTasks);
    response.setOverdueTasks(overdueTasks);
    response.setOpenTasks(openTasks);
    response.setInProgressTasks(inProgressTasks);
    response.setInReviewTasks(inReviewTasks);
    response.setResolvedTasks(resolvedTasks);
    response.setDoneTasks(doneTasks);
    response.setOverdueTasksList(overdueTasksList);
    response.setUpcomingTasks(upcomingTasks);

    return response;
  }
}
