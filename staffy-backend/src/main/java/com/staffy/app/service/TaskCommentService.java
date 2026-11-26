package com.staffy.app.service;

import com.staffy.app.dto.CommentRequest;
import com.staffy.app.dto.CommentResponse;
import com.staffy.app.exception.ForbiddenException;
import com.staffy.app.exception.ResourceNotFoundException;
import com.staffy.app.model.Role;
import com.staffy.app.model.Task;
import com.staffy.app.model.TaskComment;
import com.staffy.app.model.User;
import com.staffy.app.repository.TaskCommentRepository;
import com.staffy.app.repository.TaskRepository;
import com.staffy.app.repository.UserRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;

@Service
public class TaskCommentService {

  @Autowired private TaskCommentRepository taskCommentRepository;

  @Autowired private TaskRepository taskRepository;

  // ADD TASK COMMENT
  public CommentResponse addComment(CommentRequest commentRequest, Long taskId, User currentUser) {
    Task task =
        taskRepository
            .findById(taskId)
            .orElseThrow(
                () -> new ResourceNotFoundException("Task not found with " + "taskId: " + taskId));

    if (currentUser.getRole() == Role.EMPLOYEE
        && !task.getAssignedEmployee().getId().equals(currentUser.getId())) {
      throw new ForbiddenException(
          "Employee is not allowed to add comments to tasks not assigned to them");
    }

//    if (currentUser.getRole() == Role.MANAGER
//        && !task.getAssignedBy().getId().equals(currentUser.getId())) {
//      throw new ForbiddenException(
//          "Manager is not allowed to add comment to tasks that were not created by him/her.");
//    }

    TaskComment comment = new TaskComment();
    comment.setContent(commentRequest.getContent());
    comment.setTask(task);
    comment.setUser(currentUser);
    comment.setCreatedAt(LocalDateTime.now());

    TaskComment savedComment = taskCommentRepository.save(comment);

    return mapToResponse(savedComment);
  }

  // GET ALL COMMENTS OF A TASK BY TASKID
  public List<CommentResponse> getCommentsByTaskId(Long taskId, User currentUser) {
    Task task =
        taskRepository
            .findById(taskId)
            .orElseThrow(
                () -> new ResourceNotFoundException("Task not found " + "with taskId: " + taskId));

    if (currentUser.getRole() == Role.EMPLOYEE
        && !task.getAssignedEmployee().getId().equals(currentUser.getId())) {
      throw new ForbiddenException("Unauthorized to view comments of this task.");
    }

//    if (currentUser.getRole() == Role.MANAGER
//        && !task.getAssignedBy().getId().equals(currentUser.getId())) {
//      throw new ForbiddenException(
//          "Manager is not allowed to view comments of tasks that were not created by him/her.");
//    }

    List<TaskComment> taskCommentList =
        taskCommentRepository.findByTaskIdOrderByCreatedAtAsc(taskId);

    return taskCommentList.stream().map(this::mapToResponse).toList();
  }

  private CommentResponse mapToResponse(TaskComment taskComment) {
    CommentResponse commentResponse = new CommentResponse();
    commentResponse.setId(taskComment.getId());
    commentResponse.setContent(taskComment.getContent());
    commentResponse.setUsername(taskComment.getUser().getUsername());
    commentResponse.setCreatedAt(taskComment.getCreatedAt());

    return commentResponse;
  }
}
