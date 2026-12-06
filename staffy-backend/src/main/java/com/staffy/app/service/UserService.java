package com.staffy.app.service;

import com.staffy.app.dto.LoginRequest;
import com.staffy.app.dto.LoginResponse;
import com.staffy.app.dto.UserRequest;
import com.staffy.app.dto.UserResponse;
import com.staffy.app.exception.ForbiddenException;
import com.staffy.app.exception.IncorrectPasswordException;
import com.staffy.app.exception.ResourceNotFoundException;
import com.staffy.app.model.Role;
import com.staffy.app.model.User;
import com.staffy.app.repository.UserRepository;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.security.core.userdetails.UsernameNotFoundException;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Optional;

@Service
public class UserService {

  @Autowired private UserRepository repo;

  @Autowired private JwtService jwtService;

  private final BCryptPasswordEncoder encoder = new BCryptPasswordEncoder();

  public Page<UserResponse> getAllUsers(int page, int size, String sortBy) {
    Pageable pageable = PageRequest.of(page, size, Sort.by(sortBy));

    Page<User> users = repo.findAll(pageable);
    return users.map(this::mapToResponse);
  }

  public List<UserResponse> getAllEmployees() {
    return repo.findByRole(Role.EMPLOYEE).stream().map(this::mapToResponse).toList();
  }

  public UserResponse addUser(UserRequest request) {

    if (repo.findByEmail(request.getEmail()).isPresent()) {
      throw new RuntimeException("Email already present");
    }

    if (repo.findByUsername(request.getUsername()).isPresent()) {
      throw new RuntimeException("Username already present");
    }

    User user = new User();
    user.setName(request.getName());
    user.setEmail(request.getEmail());
    user.setUsername(request.getUsername());
    user.setPassword(encoder.encode(request.getPassword()));
    user.setRole(request.getRole());

    // Only employees report to a manager; admins and managers may have none.
    if (request.getManagerId() != null) {
      User manager = repo.findById(request.getManagerId())
              .orElseThrow(() -> new ResourceNotFoundException("Invalid Manager Id"));
      //check if the user that is being assigned as manager is actually a manager or not
      if (manager.getRole() != Role.MANAGER) {
        throw new IllegalArgumentException("Assigned user is not a manager");
      }
      user.setManager(manager);
    } else if (request.getRole() == Role.EMPLOYEE) {
      throw new IllegalArgumentException("An employee needs a manager");
    }

    User savedUser = repo.save(user);

    return mapToResponse(savedUser);
  }

  public UserResponse getUserById(Long id) {
    User user =
        repo.findById(id).orElseThrow(() -> new RuntimeException("User not found by id: " + id));

    return mapToResponse(user);
  }

  public LoginResponse authenticate(LoginRequest request) {
    User user =
        repo.findByUsername(request.getUsername())
            .orElseThrow(() -> new UsernameNotFoundException("Username not found"));

    if (!encoder.matches(request.getPassword(), user.getPassword())) {
      throw new IncorrectPasswordException("Incorrect Password");
    }

    return loginResponseFor(user);
  }

  /** Builds the login response (with a fresh JWT) for an already-verified user. */
  public LoginResponse loginResponseFor(User user) {
    LoginResponse response = new LoginResponse();

    response.setId(user.getId());
    response.setName(user.getName());
    response.setUsername(user.getUsername());
    response.setRole(user.getRole());

    // Jwt generation
    String token = jwtService.generateToken(user);
    response.setToken(token);

    return response;
  }

  public UserResponse mapToResponse(User user) {
    UserResponse response = new UserResponse();
    response.setId(user.getId());
    response.setUsername(user.getUsername());
    response.setName(user.getName());
    response.setEmail(user.getEmail());
    response.setRole(user.getRole());

    if (user.getManager() != null) {
      response.setManagerId(user.getManager().getId());
    }

    return response;
  }

  public Page<UserResponse> getEmployeesUnderManager(Long managerId, int page, int size, String sortBy) {
    Pageable pageable = PageRequest.of(page, size, Sort.by(sortBy));

    Page<User> users = repo.findByManager_Id(managerId, pageable);
    return users.map(this::mapToResponse);
  }
}
