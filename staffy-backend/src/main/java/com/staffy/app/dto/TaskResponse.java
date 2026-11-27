package com.staffy.app.dto;

import com.staffy.app.model.TaskStatus;
import lombok.Data;

import java.time.LocalDate;
import java.time.LocalDateTime;

@Data
public class TaskResponse {

    private Long id;

    private String title;

    private String description;

    private TaskStatus status;

    private LocalDate deadline;

    private Long assignedEmployeeId;

    private String assignedEmployeeName;

    private String assignedByName;

    private LocalDateTime updatedAt;
}
