package com.staffy.app.demo;

import com.staffy.app.model.Role;
import com.staffy.app.model.Task;
import com.staffy.app.model.TaskComment;
import com.staffy.app.model.TaskStatus;
import com.staffy.app.model.User;
import com.staffy.app.repository.TaskCommentRepository;
import com.staffy.app.repository.TaskRepository;
import com.staffy.app.repository.UserRepository;
import java.security.SecureRandom;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.Base64;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

/**
 * Seeds a small sample company for the public demo: 1 admin, 2 managers, 5 employees and ~25 tasks
 * in every state (overdue, due soon, stuck, done), so every copilot question has a good answer.
 *
 * <p>Only active when demo.enabled=true. On startup it seeds only if there are no users. The
 * scheduled reset (demo.reset-cron) WIPES ALL users, tasks and comments and seeds again.
 */
@Slf4j
@Component
@RequiredArgsConstructor
@ConditionalOnProperty(prefix = "demo", name = "enabled", havingValue = "true")
public class DemoDataSeeder implements ApplicationRunner {

  /** Username of the demo account used by the one-click login for each role. */
  public static final Map<Role, String> DEMO_LOGINS =
      Map.of(Role.ADMIN, "admin", Role.MANAGER, "priya_manager", Role.EMPLOYEE, "aarav");

  private final UserRepository userRepository;
  private final TaskRepository taskRepository;
  private final TaskCommentRepository commentRepository;
  private final JdbcTemplate jdbc;
  private final DemoProperties props;
  private final BCryptPasswordEncoder encoder = new BCryptPasswordEncoder();

  private record DemoUser(String username, String name, Role role, String manager) {}

  /**
   * One demo task. Dates are relative to today so the data never goes stale: deadline in days from
   * today, days since the last change, and days since completion (DONE only).
   */
  private record DemoTask(
      String title,
      String description,
      String assignee,
      TaskStatus status,
      int deadlineInDays,
      int updatedDaysAgo,
      Integer completedDaysAgo) {}

  private record DemoComment(int taskIndex, String author, String content, int daysAgo) {}

  private static final List<DemoUser> USERS =
      List.of(
          new DemoUser("admin", "Anita Desai", Role.ADMIN, null),
          new DemoUser("priya_manager", "Priya Sharma", Role.MANAGER, null),
          new DemoUser("rahul_manager", "Rahul Verma", Role.MANAGER, null),
          new DemoUser("aarav", "Aarav Mehta", Role.EMPLOYEE, "priya_manager"),
          new DemoUser("neha", "Neha Kapoor", Role.EMPLOYEE, "priya_manager"),
          new DemoUser("rohan", "Rohan Iyer", Role.EMPLOYEE, "priya_manager"),
          new DemoUser("sara", "Sara Khan", Role.EMPLOYEE, "rahul_manager"),
          new DemoUser("vikram", "Vikram Rao", Role.EMPLOYEE, "rahul_manager"));

  private static final TaskStatus OPEN = TaskStatus.OPEN;
  private static final TaskStatus IN_PROGRESS = TaskStatus.IN_PROGRESS;
  private static final TaskStatus IN_REVIEW = TaskStatus.IN_REVIEW;
  private static final TaskStatus RESOLVED = TaskStatus.RESOLVED;
  private static final TaskStatus DONE = TaskStatus.DONE;

  private static final List<DemoTask> TASKS =
      List.of(
          // Aarav (demo employee): a bit of everything
          new DemoTask("Fix checkout payment timeout", "Payments time out after 30s for some card types. Find the cause and fix it.", "aarav", IN_PROGRESS, 1, 1, null),
          new DemoTask("Write release notes for v2.4", "Summarise the new features and fixes for customers.", "aarav", OPEN, -2, 6, null),
          new DemoTask("Add input validation to signup form", "Validate email, phone and password strength on the client and server.", "aarav", OPEN, 3, 2, null),
          new DemoTask("Migrate user avatars to S3", "Move avatar uploads from local disk to S3 and update the URLs.", "aarav", IN_PROGRESS, 5, 12, null),
          new DemoTask("Review pull request for search filters", "Review the new filters on the orders page.", "aarav", IN_REVIEW, 2, 3, null),
          new DemoTask("Update API docs for /orders", "Document the new pagination parameters.", "aarav", DONE, -5, 4, 4),
          new DemoTask("Fix flaky login test", "The login end-to-end test fails about 1 run in 10.", "aarav", RESOLVED, -1, 1, null),
          // Neha: overloaded
          new DemoTask("Design onboarding email sequence", "Three emails for new users in their first week.", "neha", OPEN, 4, 1, null),
          new DemoTask("Redesign settings page", "Group settings into tabs and simplify the layout.", "neha", IN_PROGRESS, 2, 11, null),
          new DemoTask("Accessibility audit of dashboard", "Check contrast, keyboard navigation and screen-reader labels.", "neha", OPEN, -3, 8, null),
          new DemoTask("Create icons for mobile app", "Twelve icons in the new style for the mobile navigation.", "neha", OPEN, 6, 2, null),
          new DemoTask("Usability test with 5 customers", "Run and record five 30-minute sessions on the new checkout.", "neha", IN_PROGRESS, 7, 2, null),
          new DemoTask("Dark mode color tokens", "Define the dark theme colour tokens for the design system.", "neha", IN_REVIEW, 1, 14, null),
          new DemoTask("Landing page hero copy", "New headline and subheading for the landing page.", "neha", DONE, -8, 9, 9),
          // Rohan: light load
          new DemoTask("Set up nightly database backups", "Automated backups with 14-day retention, plus a restore test.", "rohan", IN_PROGRESS, 4, 3, null),
          new DemoTask("Rotate expired TLS certificates", "Renew the certificates for the API and admin domains.", "rohan", DONE, -2, 2, 2),
          new DemoTask("Add CPU alerts for API servers", "Alert when CPU stays above 85% for 10 minutes.", "rohan", RESOLVED, 0, 1, null),
          // Sara (Rahul's team)
          new DemoTask("Prepare Q4 sales report", "Revenue by region and product for the leadership meeting.", "sara", IN_PROGRESS, 2, 2, null),
          new DemoTask("Clean up CRM duplicate contacts", "Merge duplicate contacts created by the old import.", "sara", OPEN, -4, 10, null),
          new DemoTask("Onboard Acme Corp account", "Kick-off call, account setup and training for Acme Corp.", "sara", IN_REVIEW, 3, 13, null),
          new DemoTask("Update pricing sheet", "Reflect the new annual plans in the sales pricing sheet.", "sara", DONE, -6, 6, 6),
          // Vikram (Rahul's team)
          new DemoTask("Plan customer webinar", "Topic, speakers and invite list for next month's webinar.", "vikram", OPEN, 10, 1, null),
          new DemoTask("Follow up on 12 open support tickets", "Reply to every ticket older than 3 days.", "vikram", IN_PROGRESS, -1, 4, null),
          new DemoTask("Translate help center to Hindi", "Translate the top 20 help articles.", "vikram", OPEN, 14, 2, null),
          new DemoTask("Renew SaaS vendor contracts", "Renew the analytics and email vendor contracts.", "vikram", DONE, -12, 12, 12));

  private static final List<DemoComment> COMMENTS =
      List.of(
          new DemoComment(0, "aarav", "Looks like the gateway retries twice before giving up. Testing a longer timeout now.", 1),
          new DemoComment(0, "priya_manager", "Thanks. This is blocking two customers, please prioritise it.", 1),
          new DemoComment(3, "aarav", "Waiting on S3 bucket permissions from ops.", 12),
          new DemoComment(4, "aarav", "Left a few comments on naming; otherwise looks good.", 3),
          new DemoComment(8, "neha", "First draft done, waiting for feedback.", 11),
          new DemoComment(12, "priya_manager", "Can we get this reviewed this week?", 5),
          new DemoComment(19, "sara", "Waiting for Acme to confirm the training date.", 13),
          new DemoComment(22, "rahul_manager", "Customers are asking about these, please close them out.", 2));

  @Override
  @Transactional
  public void run(ApplicationArguments args) {
    if (userRepository.count() > 0) {
      log.info("Demo mode: database already has users, skipping seed.");
      return;
    }
    seed();
  }

  /** Wipes everything and seeds again, so visitors' changes don't pile up. */
  @Scheduled(cron = "${demo.reset-cron:-}")
  @Transactional
  public void reset() {
    log.info("Demo mode: resetting demo data.");
    commentRepository.deleteAllInBatch();
    taskRepository.deleteAllInBatch();
    jdbc.update("UPDATE users SET manager_id = NULL");
    userRepository.deleteAllInBatch();
    seed();
  }

  private void seed() {
    String password = demoPassword();
    LocalDate today = LocalDate.now();
    LocalDateTime now = LocalDateTime.now();

    Map<String, User> users = new HashMap<>();
    for (DemoUser u : USERS) {
      User user = new User();
      user.setUsername(u.username());
      user.setName(u.name());
      user.setEmail(u.username() + "@staffy.demo");
      user.setPassword(encoder.encode(password));
      user.setRole(u.role());
      user.setManager(u.manager() == null ? null : users.get(u.manager()));
      users.put(u.username(), userRepository.save(user));
    }

    List<Task> tasks =
        TASKS.stream()
            .map(
                t -> {
                  User assignee = users.get(t.assignee());
                  Task task = new Task();
                  task.setTitle(t.title());
                  task.setDescription(t.description());
                  task.setStatus(t.status());
                  task.setDeadline(today.plusDays(t.deadlineInDays()));
                  if (t.completedDaysAgo() != null) {
                    task.setCompletedAt(today.minusDays(t.completedDaysAgo()));
                  }
                  task.setAssignedEmployee(assignee);
                  task.setAssignedBy(assignee.getManager());
                  return task;
                })
            .toList();
    tasks = taskRepository.saveAllAndFlush(tasks);

    // Hibernate sets updatedAt to "now" on insert; backdate it so some tasks look stuck.
    for (int i = 0; i < tasks.size(); i++) {
      jdbc.update(
          "UPDATE task SET updated_at = ? WHERE id = ?",
          now.minusDays(TASKS.get(i).updatedDaysAgo()),
          tasks.get(i).getId());
    }

    for (DemoComment c : COMMENTS) {
      TaskComment comment = new TaskComment();
      comment.setTask(tasks.get(c.taskIndex()));
      comment.setUser(users.get(c.author()));
      comment.setContent(c.content());
      comment.setCreatedAt(now.minusDays(c.daysAgo()));
      commentRepository.save(comment);
    }

    log.info("Demo mode: seeded {} users, {} tasks, {} comments.", users.size(), tasks.size(), COMMENTS.size());
  }

  /** Demo accounts share DEMO_PASSWORD. Without one, a random password is used (one-click login still works). */
  private String demoPassword() {
    if (props.password() != null && !props.password().isBlank()) {
      return props.password();
    }
    byte[] bytes = new byte[24];
    new SecureRandom().nextBytes(bytes);
    log.warn("Demo mode: DEMO_PASSWORD is not set; demo accounts get a random password (use the demo login buttons).");
    return Base64.getUrlEncoder().encodeToString(bytes);
  }
}
