import { useContext, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import {
  Check,
  History,
  Loader2,
  Plus,
  Send,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { AuthContext } from "../../context/AuthContext";
import {
  confirmAction,
  createConversation,
  deleteConversation,
  getConversation,
  listConversations,
  rejectAction,
  streamChat,
} from "../../services/copilotService";

const SUGGESTIONS = {
  EMPLOYEE: [
    "What should I work on today?",
    "Which of my tasks are overdue?",
    "Move my first open task to In Progress",
  ],
  MANAGER: [
    "Who's overloaded this week?",
    "What's stuck?",
    "Create a task for an employee to update the docs, due next Friday",
  ],
  ADMIN: ["Who's overloaded?", "What's stuck for more than 3 days?"],
};

// Messages from the API -> what the panel shows (tool plumbing is hidden).
function toView(conversation) {
  const items = conversation.messages
    .filter((m) => (m.role === "user" || m.role === "assistant") && m.content)
    .map((m) => ({ id: `m${m.id}`, kind: m.role, text: m.content }));
  for (const a of conversation.pending_actions || []) {
    items.push({ id: a.id, kind: "confirm", actionId: a.id, summary: a.summary, state: "pending" });
  }
  return items;
}

function Markdown({ text }) {
  return (
    <div className="prose-copilot text-sm leading-relaxed">
      <ReactMarkdown
        components={{
          ul: (p) => <ul className="list-disc pl-5 my-1 space-y-0.5" {...p} />,
          ol: (p) => <ol className="list-decimal pl-5 my-1 space-y-0.5" {...p} />,
          p: (p) => <p className="my-1" {...p} />,
          strong: (p) => <strong className="font-semibold" {...p} />,
          a: (p) => <a className="text-blue-600 underline" {...p} />,
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}

function ConfirmCard({ item, onDecide }) {
  const busy = item.state === "working";
  const pending = item.state === "pending" || busy;
  return (
    <div className="border border-amber-300 bg-amber-50 rounded-xl p-3 text-sm">
      <div className="text-xs font-semibold uppercase tracking-wide text-amber-700 mb-1">
        Confirm action
      </div>
      <div className="text-gray-800">{item.summary}</div>
      {pending ? (
        <div className="flex gap-2 mt-3">
          <button
            disabled={busy}
            onClick={() => onDecide(item, true)}
            className="flex items-center gap-1 bg-blue-600 text-white px-3 py-1.5 rounded-lg hover:bg-blue-700 disabled:opacity-60"
          >
            {busy ? <Loader2 size={14} className="animate-spin" /> : <Check size={14} />}
            Confirm
          </button>
          <button
            disabled={busy}
            onClick={() => onDecide(item, false)}
            className="px-3 py-1.5 rounded-lg border border-gray-300 hover:bg-white disabled:opacity-60"
          >
            Cancel
          </button>
        </div>
      ) : (
        <div className="mt-2 text-xs text-gray-500">
          {item.state === "confirmed" ? "Confirmed" : item.state === "rejected" ? "Cancelled" : "Not applied"}
        </div>
      )}
    </div>
  );
}

export default function CopilotPanel() {
  const { user } = useContext(AuthContext);
  const [open, setOpen] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const [items, setItems] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [toolLabel, setToolLabel] = useState(null);
  const [error, setError] = useState(null);
  const [history, setHistory] = useState(null); // null = closed
  const bottomRef = useRef(null);
  const abortRef = useRef(null);
  const idCounter = useRef(0);
  const nextId = (prefix) => `${prefix}${++idCounter.current}`;

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [items, toolLabel]);

  useEffect(() => () => abortRef.current?.abort(), []);

  const newChat = () => {
    abortRef.current?.abort();
    setConversationId(null);
    setItems([]);
    setError(null);
    setHistory(null);
  };

  const openHistory = async () => {
    if (history) return setHistory(null);
    try {
      setHistory(await listConversations());
    } catch (e) {
      setError(e.message);
    }
  };

  const loadConversation = async (id) => {
    try {
      const conversation = await getConversation(id);
      setConversationId(id);
      setItems(toView(conversation));
      setHistory(null);
      setError(null);
    } catch (e) {
      setError(e.message);
    }
  };

  const removeConversation = async (id) => {
    await deleteConversation(id);
    setHistory((h) => h.filter((c) => c.id !== id));
    if (id === conversationId) newChat();
  };

  const send = async (text) => {
    const content = (text ?? input).trim();
    if (!content || busy) return;
    setInput("");
    setError(null);
    setBusy(true);

    const replyId = nextId("r");
    setItems((prev) => [
      ...prev,
      { id: nextId("u"), kind: "user", text: content },
      { id: replyId, kind: "assistant", text: "", streaming: true },
    ]);
    const appendToReply = (more) =>
      setItems((prev) =>
        prev.map((it) => (it.id === replyId ? { ...it, text: it.text + more } : it)),
      );

    try {
      let id = conversationId;
      if (!id) {
        id = (await createConversation()).id;
        setConversationId(id);
      }
      abortRef.current = new AbortController();
      await streamChat(
        id,
        content,
        (event) => {
          if (event.type === "token") {
            setToolLabel(null);
            appendToReply(event.text);
          } else if (event.type === "tool") {
            setToolLabel(event.label);
          } else if (event.type === "confirm") {
            setToolLabel(null);
            setItems((prev) => [
              ...prev,
              { id: event.action_id, kind: "confirm", actionId: event.action_id, summary: event.summary, state: "pending" },
            ]);
          } else if (event.type === "error") {
            setError(event.message);
          }
        },
        abortRef.current.signal,
      );
    } catch (e) {
      if (e.name !== "AbortError") setError(e.message);
    } finally {
      setBusy(false);
      setToolLabel(null);
      // Drop the reply bubble if nothing was streamed into it (e.g. only a confirm card).
      setItems((prev) =>
        prev
          .filter((it) => !(it.id === replyId && !it.text))
          .map((it) => (it.id === replyId ? { ...it, streaming: false } : it)),
      );
    }
  };

  const decide = async (item, yes) => {
    const setState = (state) =>
      setItems((prev) => prev.map((it) => (it.id === item.id ? { ...it, state } : it)));
    setState("working");
    try {
      const result = yes ? await confirmAction(item.actionId) : await rejectAction(item.actionId);
      setState(result.status);
      setItems((prev) => [...prev, { id: nextId("a"), kind: "assistant", text: result.message }]);
      if (result.status === "confirmed") {
        window.dispatchEvent(new CustomEvent("staffy:tasks-changed"));
      }
    } catch (e) {
      setState("failed");
      setError(e.message);
    }
  };

  if (!user) return null;
  const suggestions = SUGGESTIONS[user.role] || SUGGESTIONS.EMPLOYEE;

  return (
    <>
      {!open && (
        <button
          onClick={() => setOpen(true)}
          className="fixed bottom-6 right-6 z-40 flex items-center gap-2 bg-blue-600 text-white pl-4 pr-5 py-3 rounded-full shadow-lg hover:bg-blue-700 transition"
          aria-label="Open Staffy Copilot"
        >
          <Sparkles size={18} />
          <span className="font-medium">Ask Copilot</span>
        </button>
      )}

      {open && (
        <aside className="fixed inset-0 sm:inset-auto sm:right-4 sm:bottom-4 sm:top-20 sm:w-[420px] z-50 flex flex-col bg-white sm:rounded-2xl shadow-2xl border border-gray-200 overflow-hidden">
          <header className="flex items-center gap-2 px-4 h-14 border-b bg-gradient-to-r from-blue-600 to-indigo-600 text-white">
            <Sparkles size={18} />
            <div className="flex-1">
              <div className="font-semibold leading-tight">Staffy Copilot</div>
              <div className="text-[11px] opacity-80 leading-tight">
                Acts as {user.name || user.username} · {user.role}
              </div>
            </div>
            <button onClick={openHistory} title="Past conversations" className="p-1.5 rounded hover:bg-white/20">
              <History size={18} />
            </button>
            <button onClick={newChat} title="New conversation" className="p-1.5 rounded hover:bg-white/20">
              <Plus size={18} />
            </button>
            <button onClick={() => setOpen(false)} title="Close" className="p-1.5 rounded hover:bg-white/20">
              <X size={18} />
            </button>
          </header>

          {history && (
            <div className="border-b max-h-64 overflow-y-auto bg-gray-50">
              {history.length === 0 && (
                <div className="p-4 text-sm text-gray-500">No conversations yet.</div>
              )}
              {history.map((c) => (
                <div key={c.id} className="flex items-center px-4 py-2 hover:bg-gray-100 text-sm">
                  <button className="flex-1 text-left truncate" onClick={() => loadConversation(c.id)}>
                    {c.title}
                  </button>
                  <button
                    onClick={() => removeConversation(c.id)}
                    className="p-1 text-gray-400 hover:text-red-600"
                    title="Delete"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              ))}
            </div>
          )}

          <div className="flex-1 overflow-y-auto px-4 py-4 space-y-3 bg-gray-50">
            {items.length === 0 && (
              <div className="text-center mt-6">
                <div className="mx-auto w-12 h-12 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center mb-3">
                  <Sparkles size={22} />
                </div>
                <div className="font-semibold text-gray-800">How can I help?</div>
                <div className="text-sm text-gray-500 mt-1 mb-4">
                  I use your real Staffy data and only what you're allowed to see.
                  Changes always need your confirmation.
                </div>
                <div className="space-y-2">
                  {suggestions.map((s) => (
                    <button
                      key={s}
                      onClick={() => send(s)}
                      className="block w-full text-left text-sm bg-white border border-gray-200 rounded-lg px-3 py-2 hover:border-blue-400 hover:bg-blue-50"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {items.map((item) =>
              item.kind === "user" ? (
                <div key={item.id} className="flex justify-end">
                  <div className="max-w-[85%] bg-blue-600 text-white rounded-2xl rounded-br-sm px-3 py-2 text-sm whitespace-pre-wrap">
                    {item.text}
                  </div>
                </div>
              ) : item.kind === "confirm" ? (
                <ConfirmCard key={item.id} item={item} onDecide={decide} />
              ) : (
                <div key={item.id} className="flex">
                  <div className="max-w-[90%] bg-white border border-gray-200 rounded-2xl rounded-bl-sm px-3 py-2 text-gray-800">
                    {item.text ? (
                      <Markdown text={item.text} />
                    ) : (
                      <Loader2 size={16} className="animate-spin text-gray-400" />
                    )}
                  </div>
                </div>
              ),
            )}

            {toolLabel && (
              <div className="flex items-center gap-2 text-xs text-gray-500">
                <Loader2 size={14} className="animate-spin" />
                {toolLabel}…
              </div>
            )}
            {error && (
              <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">
                {error}
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <form
            className="border-t p-3 flex items-end gap-2 bg-white"
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
          >
            <textarea
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send();
                }
              }}
              placeholder="Ask about your tasks…"
              maxLength={4000}
              className="flex-1 resize-none border border-gray-300 rounded-xl px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 max-h-32"
            />
            <button
              type="submit"
              disabled={busy || !input.trim()}
              className="p-2.5 rounded-xl bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50"
              aria-label="Send"
            >
              {busy ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
            </button>
          </form>
        </aside>
      )}
    </>
  );
}
