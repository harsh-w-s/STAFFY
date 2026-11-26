package com.staffy.app.model;

public enum TaskStatus {
    OPEN,
    IN_PROGRESS,
    IN_REVIEW,
    RESOLVED,
    DONE
}

// RESOLVED => Work finished by employee.
// DONE => Manager/admin verified and finalized.