package com.staffy.app.dto;

import lombok.Getter;
import lombok.Setter;
import org.springframework.data.domain.Page;

@Getter
@Setter
public class ManagerDashboardResponse {

    private Long totalTeamMembers;

    private Long totalTasks;

    private Long activeTasks;

    private Long completedTasks;

    private Long overdueTasks;

    private Long openTasks;

    private Long inProgressTasks;

    private Long inReviewTasks;

    private Long resolvedTasks;

    private Long doneTasks;

    private Page<TopPerformerResponse> topPerformers;

    private Page<OverdueTaskResponse> overdueTasksList;
}
