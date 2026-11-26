package com.staffy.app.controller;

import com.staffy.app.dto.AdminDashboardResponse;
import com.staffy.app.dto.EmployeeDashboardResponse;
import com.staffy.app.dto.ManagerDashboardResponse;
import com.staffy.app.model.User;
import com.staffy.app.security.CustomUserDetails;
import com.staffy.app.service.DashboardService;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/dashboard")
@RequiredArgsConstructor
public class DashboardController {

    private final DashboardService dashboardService;

    //GET STATS FOR ADMIN
    @GetMapping("/admin")
    @PreAuthorize("hasRole('ADMIN')")
    public ResponseEntity<AdminDashboardResponse> getStatsForAdmin(Authentication authentication) {

//        User user = ((CustomUserDetails) authentication.getPrincipal()).getUser();

        return ResponseEntity.ok().body(dashboardService.statsForAdmin());
    }

    @GetMapping("/manager")
    @PreAuthorize("hasRole('MANAGER')")
    public ResponseEntity<ManagerDashboardResponse> getStatsForManager(Authentication authentication) {

        User user = ((CustomUserDetails) authentication.getPrincipal()).getUser();

    return ResponseEntity.ok().body(dashboardService.statsForManager(user.getId()));
    }

    @GetMapping("/employee")
    @PreAuthorize("hasRole('EMPLOYEE')")
    public ResponseEntity<EmployeeDashboardResponse> getStatsForEmployee(Authentication authentication) {

        User employee = ((CustomUserDetails) authentication.getPrincipal()).getUser();

        return ResponseEntity.ok(
                dashboardService.statsForEmployee(employee.getId())
        );
    }
}
