package com.staffy.app.dto;

import com.staffy.app.model.TaskStatus;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.Setter;

import java.time.LocalDate;

@Getter
@Setter
@AllArgsConstructor
public class EmployeeTaskResponse {

    private Long id;

    private String title;

    private LocalDate deadline;

    private TaskStatus status;
}
