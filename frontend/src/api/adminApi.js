import apiClient from "./client";

// Create a new user (Employee, Manager, or Admin) under the current organization
export async function createUserApi(payload) {
  const { data } = await apiClient.post("/api/v1/admin/users", payload);
  return data;
}

// List all users in the current organization
export async function listUsersApi() {
  const { data } = await apiClient.get("/api/v1/admin/users");
  return data;
}

// Update a user's role or active status
export async function updateUserApi(userId, payload) {
  const { data } = await apiClient.patch(`/api/v1/admin/users/${userId}`, payload);
  return data;
}

// Fetch the current organization's connected database integration
export async function getDbIntegrationApi() {
  const { data } = await apiClient.get("/api/v1/admin/integrations/database");
  return data;
}

// Connect a new external PostgreSQL database
export async function connectDbApi(payload) {
  const { data } = await apiClient.post("/api/v1/admin/integrations/database", payload);
  return data;
}

// Update the existing external database connection
export async function updateDbApi(payload) {
  const { data } = await apiClient.put("/api/v1/admin/integrations/database", payload);
  return data;
}

// Disconnect/remove the external database integration
export async function deleteDbApi() {
  const { data } = await apiClient.delete("/api/v1/admin/integrations/database");
  return data;
}
