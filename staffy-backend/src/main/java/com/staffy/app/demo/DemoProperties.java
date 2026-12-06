package com.staffy.app.demo;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Demo mode settings (DEMO_ENABLED, DEMO_PASSWORD, DEMO_RESET_CRON).
 *
 * <p>Demo mode is for the public demo only: it seeds a sample company into an empty database and
 * can wipe and re-seed everything on a schedule. Never enable it against real data.
 */
@ConfigurationProperties(prefix = "demo")
public record DemoProperties(boolean enabled, String password, String resetCron) {}
