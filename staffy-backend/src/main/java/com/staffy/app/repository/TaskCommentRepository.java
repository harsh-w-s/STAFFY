package com.staffy.app.repository;

import com.staffy.app.model.TaskComment;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface TaskCommentRepository extends JpaRepository<TaskComment, Long> {

    public List<TaskComment> findByTaskIdOrderByCreatedAtAsc(Long taskId);
}
