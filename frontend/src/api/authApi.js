import apiClient from "./client";

// Register a new company + initial Admin user
export async function registerCompanyApi(payload) {
  const { data } = await apiClient.post("/api/v1/auth/register-organization", payload);
  return data;
}

// Log in with email and password
export async function loginApi(payload) {
  const { data } = await apiClient.post("/api/v1/auth/login", payload);
  return data;
}

// Fetch currently logged-in user's profile
export async function getMeApi() {
  const { data } = await apiClient.get("/api/v1/auth/me");
  return data;
}
