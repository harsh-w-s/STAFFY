package com.staffy.app.dto;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.Setter;

@Getter
@Setter
@AllArgsConstructor
public class TopPerformerResponse {

    private Long employeeId;

    private String employeeName;

    private Long completedTasksInLast30Days;
}
