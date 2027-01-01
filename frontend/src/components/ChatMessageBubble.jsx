import { Bot, User as UserIcon, Wrench, Clock, Sparkles } from "lucide-react";

// Format inline **bold** and `code` spans cleanly into React elements
function formatInline(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return (
        <strong key={i} className="font-semibold text-slate-900">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return (
        <code
          key={i}
          className="px-1.5 py-0.5 mx-0.5 rounded bg-slate-100 text-blue-700 font-mono text-xs"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return part;
  });
}

// Lightweight formatter for AI markdown (headings, bullet lists, numbered lists, paragraphs)
function FormattedAiContent({ content }) {
  const lines = (content || "").split("\n");

  return (
    <div className="space-y-1.5 text-sm leading-relaxed text-slate-800">
      {lines.map((rawLine, idx) => {
        const line = rawLine.trim();

        if (!line) {
          return <div key={idx} className="h-1.5" />;
        }

        // Headings (### or ## or #)
        if (/^#{1,3}\s+/.test(line)) {
          const cleanHeading = line.replace(/^#{1,3}\s+/, "");
          return (
            <h4 key={idx} className="font-bold text-slate-900 pt-1">
              {formatInline(cleanHeading)}
            </h4>
          );
        }

        // Bullet list items (- item or * item)
        if (/^[-*]\s+/.test(line)) {
          const itemText = line.replace(/^[-*]\s+/, "");
          return (
            <div key={idx} className="flex items-start gap-2 pl-1">
              <span className="text-blue-600 font-bold mt-0.5">•</span>
              <span className="flex-1">{formatInline(itemText)}</span>
            </div>
          );
        }

        // Numbered list items (1. item)
        const numMatch = line.match(/^(\d+)\.\s+(.*)$/);
        if (numMatch) {
          return (
            <div key={idx} className="flex items-start gap-2 pl-1">
              <span className="text-blue-700 font-semibold min-w-[1.25rem]">
                {numMatch[1]}.
              </span>
              <span className="flex-1">{formatInline(numMatch[2])}</span>
            </div>
          );
        }

        // Regular paragraph line
        return <p key={idx}>{formatInline(rawLine)}</p>;
      })}
    </div>
  );
}

// Renders a single user or AI assistant message with formatting, tool calls & approval badge
export default function ChatMessageBubble({ message }) {
  const isUser = message.sender_type?.toLowerCase() === "user";

  return (
    <div className={`flex items-start gap-3 ${isUser ? "justify-end" : "justify-start"}`}>
      {/* Assistant Avatar */}
      {!isUser && (
        <div className="p-2 rounded-xl bg-slate-900 text-white shrink-0 mt-0.5 shadow-xs">
          <Bot className="w-4 h-4" />
        </div>
      )}

      {/* Message Bubble */}
      <div
        className={`max-w-[85%] sm:max-w-2xl rounded-2xl px-4 py-3 text-sm shadow-xs ${
          isUser
            ? "bg-blue-600 text-white rounded-br-sm leading-relaxed"
            : "bg-gradient-to-br from-white to-blue-50/40 border border-blue-200 border-l-4 border-l-blue-600 text-slate-800 rounded-bl-sm shadow-sm"
        }`}
      >
        {/* Highlighted AI Header Label */}
        {!isUser && (
          <div className="flex items-center gap-1.5 mb-2 pb-1.5 border-b border-blue-100">
            <Sparkles className="w-3.5 h-3.5 text-blue-600" />
            <span className="text-[11px] font-bold uppercase tracking-wider text-blue-700">
              OpsPilot AI Reply
            </span>
          </div>
        )}

        {/* Message Content */}
        {isUser ? (
          <div className="whitespace-pre-wrap break-words">{message.content}</div>
        ) : (
          <FormattedAiContent content={message.content} />
        )}

        {/* Tool Calls Badges (Assistant only) */}
        {!isUser && message.tool_calls && message.tool_calls.length > 0 && (
          <div className="mt-3 pt-2.5 border-t border-blue-100 flex flex-wrap items-center gap-1.5">
            <span className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-500 mr-1">
              <Wrench className="w-3 h-3" />
              Tools used:
            </span>
            {message.tool_calls.map((tc, idx) => (
              <span
                key={idx}
                className="text-[11px] font-mono px-2 py-0.5 rounded-md bg-white text-slate-700 border border-slate-200"
              >
                {tc.tool_name || tc.name || "tool"}
              </span>
            ))}
          </div>
        )}

        {/* Pending Manager Approval Banner (when an action requires approval) */}
        {!isUser && (message.approval_id || message.agent_status === "waiting_approval") && (
          <div className="mt-3 p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 flex items-start gap-2.5">
            <Clock className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
            <div className="text-xs">
              <div className="font-semibold">Waiting for Manager Approval</div>
              <div className="text-amber-700 mt-0.5">
                This action has been queued for review in the{" "}
                <span className="font-semibold">Approvals</span> tab.
                {message.approval_id && (
                  <span className="block font-mono text-[11px] mt-1 text-amber-800">
                    Request ID: {message.approval_id}
                  </span>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* User Avatar */}
      {isUser && (
        <div className="p-2 rounded-xl bg-blue-100 text-blue-700 shrink-0 mt-0.5">
          <UserIcon className="w-4 h-4" />
        </div>
      )}
    </div>
  );
}
