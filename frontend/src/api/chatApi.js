import apiClient from "./client";

// Start a new chat conversation for the logged-in user
export async function createConversationApi(title = "New Conversation") {
  const { data } = await apiClient.post("/api/v1/conversations", { title });
  return data;
}

// Fetch all conversations belonging to the logged-in user
export async function listConversationsApi() {
  const { data } = await apiClient.get("/api/v1/conversations");
  return data;
}

// Fetch full message history for a specific conversation
export async function getMessagesApi(conversationId) {
  const { data } = await apiClient.get(
    `/api/v1/conversations/${conversationId}/messages`
  );
  return data;
}

// Send a user message to the OpsPilot AI agent and get the assistant turn
export async function sendMessageApi(conversationId, content) {
  const { data } = await apiClient.post(
    `/api/v1/conversations/${conversationId}/messages`,
    { content }
  );
  return data;
}