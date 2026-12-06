package com.staffy.app.repository;

import com.staffy.app.dto.EmployeeTaskResponse;
import com.staffy.app.dto.TopPerformerResponse;
import com.staffy.app.dto.OverdueTaskResponse;
import com.staffy.app.model.Task;
import com.staffy.app.model.TaskStatus;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.time.LocalDate;

@Repository
public interface TaskRepository extends JpaRepository<Task, Long> {

    Page<Task> findByAssignedEmployeeId(Long employeeId, Pageable pageable);

    Page<Task> findByAssignedById(Long employeeId, Pageable pageable);

    Long countByStatus(TaskStatus status);

    Long countByStatusNot(TaskStatus status);

    Long countByDeadlineBeforeAndStatusNot(LocalDate localDate, TaskStatus status1);

  @Query(
      """
        SELECT new com.staffy.app.dto.TopPerformerResponse (
            u.id,
            u.name,
            COUNT(t)
        )
        FROM Task t
        JOIN t.assignedEmployee u
        WHERE t.status = com.staffy.app.model.TaskStatus.DONE
            AND t.completedAt >= :startDate
        GROUP BY u.id, u.name
        ORDER BY COUNT(t) DESC
    """)
  Page<TopPerformerResponse> findTopEmployeesByCompletedTasksSince(
      @Param("startDate") LocalDate startDate, Pageable pageable);

    @Query("""
        SELECT new com.staffy.app.dto.OverdueTaskResponse (
            t.id,
            t.title,
            t.assignedEmployee.name,
            t.deadline,
            t.status,
            0
        )
        FROM Task t
        WHERE t.deadline < :date
            AND t.status <> :status
        ORDER BY t.deadline ASC
    """)
    Page<OverdueTaskResponse> findOverdueTasks(
            @Param("date") LocalDate date,
            @Param("status") TaskStatus status,
            Pageable pageable
    );

    Long countByAssignedEmployee_Manager_Id(Long managerId);

    Long countByAssignedEmployee_Manager_IdAndStatus(
            Long managerId,
            TaskStatus status
    );

    Long countByAssignedEmployee_Manager_IdAndStatusNot(
            Long managerId,
            TaskStatus status
    );

    Long countByAssignedEmployee_Manager_IdAndDeadlineBeforeAndStatusNot(
            Long managerId,
            LocalDate deadline,
            TaskStatus status
    );

    @Query("""
        SELECT new com.staffy.app.dto.TopPerformerResponse(
            u.id,
            u.name,
            COUNT(t)
        )
        FROM Task t
        JOIN t.assignedEmployee u
        WHERE u.manager.id = :managerId
          AND t.status = com.staffy.app.model.TaskStatus.DONE
          AND t.completedAt >= :startDate
        GROUP BY u.id, u.name
        ORDER BY COUNT(t) DESC
    """)
    Page<TopPerformerResponse> findTopPerformersByManager(
            @Param("managerId") Long managerId,
            @Param("startDate") LocalDate startDate,
            Pageable pageable
    );

    @Query("""
    SELECT new com.staffy.app.dto.OverdueTaskResponse(
        t.id,
        t.title,
        t.assignedEmployee.name,
        t.deadline,
        t.status,
        0
    )
    FROM Task t
    WHERE t.assignedEmployee.manager.id = :managerId
      AND t.deadline < :date
      AND t.status <> :status
    ORDER BY t.deadline ASC
""")
    Page<OverdueTaskResponse> findOverdueTasksByManager(
            @Param("managerId") Long managerId,
            @Param("date") LocalDate date,
            @Param("status") TaskStatus status,
            Pageable pageable
    );

    //Employee dashboard queries
    Long countByAssignedEmployeeId(Long employeeId);

    Long countByAssignedEmployeeIdAndStatus(
            Long employeeId,
            TaskStatus status
    );

    Long countByAssignedEmployeeIdAndStatusNot(
            Long employeeId,
            TaskStatus status
    );

    Long countByAssignedEmployeeIdAndDeadlineBeforeAndStatusNot(
            Long employeeId,
            LocalDate deadline,
            TaskStatus status
    );

    @Query("""
    SELECT new com.staffy.app.dto.OverdueTaskResponse(
        t.id,
        t.title,
        t.assignedEmployee.name,
        t.deadline,
        t.status,
        0
    )
    FROM Task t
    WHERE t.assignedEmployee.id = :employeeId
      AND t.deadline < :date
      AND t.status <> :status
    ORDER BY t.deadline ASC
""")
    Page<OverdueTaskResponse> findOverdueTasksByEmployee(
            @Param("employeeId") Long employeeId,
            @Param("date") LocalDate date,
            @Param("status") TaskStatus status,
            Pageable pageable
    );

    @Query("""
    SELECT new com.staffy.app.dto.EmployeeTaskResponse(
        t.id,
        t.title,
        t.deadline,
        t.status
    )
    FROM Task t
    WHERE t.assignedEmployee.id = :employeeId
      AND t.status <> :status
    ORDER BY t.deadline ASC
""")
    Page<EmployeeTaskResponse> findUpcomingTasksByEmployee(
            @Param("employeeId") Long employeeId,
            @Param("status") TaskStatus status,
            Pageable pageable
    );
}
