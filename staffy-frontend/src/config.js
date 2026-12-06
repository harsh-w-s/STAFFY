// Base URL of the Spring backend. In Docker the frontend is served by Nginx, which
// proxies /api to Spring, so VITE_API_URL is "/api" there.
export const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://localhost:8080";
