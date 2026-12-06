package com.staffy.app.demo;

import com.staffy.app.dto.LoginResponse;
import com.staffy.app.exception.ResourceNotFoundException;
import com.staffy.app.model.Role;
import com.staffy.app.repository.UserRepository;
import com.staffy.app.service.UserService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import java.util.List;
import lombok.RequiredArgsConstructor;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * One-click login for the public demo. Only exists when demo.enabled=true; otherwise /demo/**
 * returns 404. It can only log in as the fixed demo accounts, never as any other user.
 */
@RestController
@RequestMapping("/demo")
@RequiredArgsConstructor
@ConditionalOnProperty(prefix = "demo", name = "enabled", havingValue = "true")
public class DemoController {

  private final UserRepository userRepository;
  private final UserService userService;

  public record DemoAccount(Role role, String username, String name) {}

  public record DemoLoginRequest(@NotNull Role role) {}

  private static final List<Role> ROLES = List.of(Role.EMPLOYEE, Role.MANAGER, Role.ADMIN);

  @GetMapping("/accounts")
  public List<DemoAccount> accounts() {
    return ROLES.stream()
        .flatMap(
            role ->
                userRepository.findByUsername(DemoDataSeeder.DEMO_LOGINS.get(role)).stream()
                    .map(u -> new DemoAccount(role, u.getUsername(), u.getName())))
        .toList();
  }

  @PostMapping("/login")
  public ResponseEntity<LoginResponse> login(@Valid @RequestBody DemoLoginRequest request) {
    String username = DemoDataSeeder.DEMO_LOGINS.get(request.role());
    if (username == null) {
      throw new ResourceNotFoundException("No demo account for role " + request.role());
    }
    var user =
        userRepository
            .findByUsername(username)
            .orElseThrow(() -> new ResourceNotFoundException("Demo account not found"));
    return ResponseEntity.ok(userService.loginResponseFor(user));
  }
}
