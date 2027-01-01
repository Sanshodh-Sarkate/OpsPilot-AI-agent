import { MessageSquare, Plus } from "lucide-react";

// Dark slate sidebar showing conversation history and a "+ New Chat" button
export default function ConversationSidebar({
  conversations,
  activeConversationId,
  onSelectConversation,
  onNewChat,
  loading,
}) {
  return (
    <aside className="w-full md:w-72 bg-slate-900 text-slate-100 border-b md:border-b-0 md:border-r border-slate-800 flex flex-col shrink-0">
      {/* Top "+ New Chat" Button */}
      <div className="p-4 border-b border-slate-800">
        <button
          type="button"
          onClick={onNewChat}
          className="w-full flex items-center justify-center gap-2 px-4 py-2.5 text-sm font-semibold text-white bg-blue-600 hover:bg-blue-700 rounded-xl transition cursor-pointer shadow-xs"
        >
          <Plus className="w-4 h-4" />
          New Chat
        </button>
      </div>

      {/* Conversation List */}
      <div className="flex-1 overflow-y-auto p-3 space-y-1 max-h-48 md:max-h-none">
        <div className="px-2 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Recent Chats
        </div>

        {loading ? (
          <p className="px-2 py-2 text-xs text-slate-400">Loading chats...</p>
        ) : conversations.length === 0 ? (
          <p className="px-2 py-2 text-xs text-slate-400">
            No conversations yet. Start a new chat!
          </p>
        ) : (
          conversations.map((conv) => {
            const isActive = conv.id === activeConversationId;
            return (
              <button
                key={conv.id}
                type="button"
                onClick={() => onSelectConversation(conv.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-left text-sm transition cursor-pointer ${
                  isActive
                    ? "bg-blue-600 text-white shadow-xs"
                    : "text-slate-300 hover:bg-slate-800 hover:text-white"
                }`}
              >
                <MessageSquare
                  className={`w-4 h-4 shrink-0 ${
                    isActive ? "text-white" : "text-slate-400"
                  }`}
                />
                <span className="truncate font-medium">
                  {conv.title || "New Conversation"}
                </span>
              </button>
            );
          })
        )}
      </div>
    </aside>
  );
}