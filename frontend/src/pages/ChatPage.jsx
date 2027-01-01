import { useEffect, useRef, useState } from "react";
import { Send, Bot, Sparkles } from "lucide-react";
import {
  createConversationApi,
  listConversationsApi,
  getMessagesApi,
  sendMessageApi,
} from "../api/chatApi";
import ConversationSidebar from "../components/ConversationSidebar";
import ChatMessageBubble from "../components/ChatMessageBubble";

// Quick starter prompts shown when starting a new chat
const STARTER_PROMPTS = [
  "Show me recent orders and their status",
  "Check payment details for recent transactions",
  "Which orders are currently pending or delayed?",
];

export default function ChatPage() {
  const [conversations, setConversations] = useState([]); // conversation record
  const [activeConversationId, setActiveConversationId] = useState(null); // selected convId
  const [messages, setMessages] = useState([]); // msg of active conv

  const [input, setInput] = useState("");  // text type by the user
  const [loadingConvs, setLoadingConvs] = useState(true); // 	Conversation list loading status
  const [loadingMessages, setLoadingMessages] = useState(false); // 	Message history loading status
  const [sending, setSending] = useState(false); // 	Whether a message is being processed
  const [error, setError] = useState("");  // Error message

  const messagesEndRef = useRef(null);
  const skipNextFetchRef = useRef(false);

  // Auto-scroll to bottom when messages or typing state changes
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  // Load user's conversations on mount 1
  useEffect(() => {
    async function loadConversations() {
      setLoadingConvs(true);
      try {
        const data = await listConversationsApi();
        setConversations(data);
        if (data.length > 0) {
          setActiveConversationId(data[0].id);
        }
      } catch (err) {
        setError(err.response?.data?.detail || "Failed to load conversations.");
      } finally {
        setLoadingConvs(false);
      }
    }
    loadConversations();
  }, []);

  // Load messages whenever the active conversation changes
  useEffect(() => {
    if (!activeConversationId) {
      setMessages([]);
      return;
    }

    // Skip fetching if we just auto-created this conversation in handleSend
    if (skipNextFetchRef.current) {
      skipNextFetchRef.current = false;
      return;
    }

    
    async function loadMessages() {
      setLoadingMessages(true);
      setError("");
      try {
        const data = await getMessagesApi(activeConversationId);
        setMessages(data);
      } catch (err) {
        setError(err.response?.data?.detail || "Failed to load messages.");
      } finally {
        setLoadingMessages(false);
      }
    }
    loadMessages();
  }, [activeConversationId]);

  // Start a fresh blank chat view (conversation is created on first message)
  const handleNewChat = () => {
    setActiveConversationId(null);
    setMessages([]);
    setError("");
  };

  // Send a message (auto-creates a conversation if none is selected)
  const handleSend = async (customText) => {
    const text = (customText ?? input).trim();
    if (!text || sending) return;

    setError("");
    setInput("");
    setSending(true);

    // Show user's message immediately in the UI
    const tempUserMsg = {
      id: `temp-${Date.now()}`,
      sender_type: "user",
      content: text,
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      let convId = activeConversationId;

      // Create a new conversation automatically if this is the first message
      if (!convId) {
        const title = text.length > 40 ? `${text.slice(0, 40)}...` : text;
        const newConv = await createConversationApi(title);
        convId = newConv.id;
        skipNextFetchRef.current = true;
        setConversations((prev) => [newConv, ...prev]);
        setActiveConversationId(convId);
      }

      const turn = await sendMessageApi(convId, text);

      // Attach tool_calls, approval_id, and agent_status onto assistant message
      const assistantMsg = {
        ...turn.assistant_message,
        tool_calls: turn.tool_calls,
        approval_id: turn.approval_id,
        agent_status: turn.agent_status,
      };

      // Replace temp user message with saved user message + append assistant reply
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== tempUserMsg.id),
        turn.user_message,
        assistantMsg,
      ]);
    } catch (err) {
      setError(
        err.response?.data?.detail || "Failed to get a response from OpsPilot."
      );
      setMessages((prev) => prev.filter((m) => m.id !== tempUserMsg.id));
      setInput(text);
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    handleSend();
  };

  return (
    <div className="h-[calc(100vh-68px)] bg-slate-50 flex flex-col md:flex-row overflow-hidden">
      {/* Left Conversation History Sidebar */}
      <ConversationSidebar
        conversations={conversations}
        activeConversationId={activeConversationId}
        onSelectConversation={(id) => setActiveConversationId(id)}
        onNewChat={handleNewChat}
        loading={loadingConvs}
      />

      {/* Right Main Chat Area */}
      <main className="flex-1 flex flex-col min-w-0">
        {/* Top Chat Header */}
        <div className="bg-white border-b border-slate-200 px-6 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="p-1.5 bg-blue-50 text-blue-600 rounded-lg">
              <Bot className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-base font-bold text-slate-900">
                OpsPilot AI Assistant
              </h1>
              <p className="text-xs text-slate-500">
                Ask about orders, payments, or request operational actions
              </p>
            </div>
          </div>
        </div>

        {/* Error Banner */}
        {error && (
          <div className="mx-6 mt-4 p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
            {error}
          </div>
        )}

        {/* Messages Scroll Area */}
        <div className="flex-1 overflow-y-auto px-4 sm:px-6 py-6 space-y-5">
          {loadingMessages ? (
            <p className="text-center text-sm text-slate-400 py-10">
              Loading conversation...
            </p>
          ) : messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center max-w-lg mx-auto py-8">
              <div className="p-3 bg-blue-50 text-blue-600 rounded-2xl mb-4">
                <Sparkles className="w-7 h-7" />
              </div>
              <h2 className="text-lg font-semibold text-slate-900">
                How can OpsPilot help you today?
              </h2>
              <p className="mt-1 text-sm text-slate-500">
                Query your company&apos;s connected database in plain English.
              </p>

              {/* Starter Prompt Buttons */}
              <div className="mt-6 flex flex-wrap justify-center gap-2">
                {STARTER_PROMPTS.map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => handleSend(prompt)}
                    className="px-3.5 py-2 text-xs font-medium text-slate-700 bg-white border border-slate-200 rounded-xl hover:border-blue-400 hover:bg-blue-50/40 transition cursor-pointer shadow-2xs"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => <ChatMessageBubble key={msg.id} message={msg} />)
          )}

          {/* Typing Indicator */}
          {sending && (
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-slate-900 text-white">
                <Bot className="w-4 h-4" />
              </div>
              <div className="px-4 py-2.5 rounded-2xl bg-white border border-slate-200 text-xs text-slate-500 italic shadow-xs">
                OpsPilot is analyzing your request...
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Bottom Message Input Bar */}
        <form
          onSubmit={handleSubmit}
          className="bg-white border-t border-slate-200 px-4 sm:px-6 py-4"
        >
          <div className="max-w-4xl mx-auto flex items-center gap-3">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={sending}
              placeholder="Ask OpsPilot about an order, payment, or customer..."
              className="flex-1 px-4 py-2.5 text-sm border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:bg-slate-100"
            />
            <button
              type="submit"
              disabled={!input.trim() || sending}
              className="inline-flex items-center gap-1.5 px-5 py-2.5 text-sm font-semibold text-white bg-blue-600 hover:bg-blue-700 rounded-xl transition disabled:opacity-50 cursor-pointer"
            >
              <Send className="w-4 h-4" />
              Send
            </button>
          </div>
        </form>
      </main>
    </div>
  );
}