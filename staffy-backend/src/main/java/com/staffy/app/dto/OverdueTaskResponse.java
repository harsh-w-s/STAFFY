package com.staffy.app.dto;

import com.staffy.app.model.TaskStatus;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.Setter;

import java.time.LocalDate;

@Setter
@Getter
@AllArgsConstructor
public class OverdueTaskResponse {

    private Long id;

    private String title;

    private String assignedEmployeeName;

    private LocalDate deadline;

    private TaskStatus status;

    private long daysOverdue;
}
