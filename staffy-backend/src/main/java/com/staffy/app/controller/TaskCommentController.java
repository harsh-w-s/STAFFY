package com.staffy.app.controller;

import com.staffy.app.dto.CommentRequest;
import com.staffy.app.dto.CommentResponse;
import com.staffy.app.model.User;
import com.staffy.app.security.CustomUserDetails;
import com.staffy.app.service.TaskCommentService;
import jakarta.validation.Valid;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/tasks")
public class TaskCommentController {

    @Autowired
    private TaskCommentService taskCommentService;

    @GetMapping("/{taskId}/comments")
    @PreAuthorize("hasAnyRole('ADMIN', 'MANAGER', 'EMPLOYEE')")
    public ResponseEntity<List<CommentResponse>> getAllComments(Authentication authentication,
                                                                @PathVariable Long taskId) {
        User currentUser = ((CustomUserDetails)authentication.getPrincipal()).getUser();

        return ResponseEntity.ok(taskCommentService.getCommentsByTaskId(taskId, currentUser));
    }

    @PostMapping("/{taskId}/comments")
    @PreAuthorize("hasAnyRole('ADMIN', 'MANAGER', 'EMPLOYEE')")
    public ResponseEntity<CommentResponse> addComment(Authentication authentication, @PathVariable Long taskId,
                                                      @Valid @RequestBody CommentRequest commentRequest) {
        User currentUser = ((CustomUserDetails)authentication.getPrincipal()).getUser();

        return ResponseEntity.status(HttpStatus.CREATED).body(taskCommentService.addComment(commentRequest, taskId,
                currentUser));
    }
}
