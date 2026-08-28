"use client";

import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import CaptureBar from "@/components/CaptureBar";
import { DailyBriefing, Item, fetchItems, fetchTodayBriefing, generateFreshBriefing, updateItem } from "@/lib/api";

interface UnreadEmail {
  id: string;
  sender: string;
  subject: string;
  date: string;
  snippet: string;
  tag: string;
  tag_color: string;
  urgency: "urgent" | "important" | "routine";
}

export default function CommandCenterPage() {
  const [briefing, setBriefing] = useState<DailyBriefing | null>(null);
  const [tasks, setTasks] = useState<Item[]>([]);
  const [emails, setEmails] = useState<UnreadEmail[]>([]);
  const [loadingBriefing, setLoadingBriefing] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    try {
      setLoadingBriefing(true);
      const [bData, tData, eData] = await Promise.all([
        fetchTodayBriefing().catch(() => null),
        fetchItems({ item_type: "task", status: "todo" }),
        fetch("http://localhost:8000/api/google/emails")
          .then((r) => (r.ok ? r.json() : []))
          .catch(() => []),
      ]);
      setBriefing(bData);
      setTasks(tData);
      setEmails(eData);
    } catch (e) {
      console.error(e);
    } finally {
      setLoadingBriefing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRefreshBriefing = async () => {
    try {
      setRefreshing(true);
      const newB = await generateFreshBriefing();
      setBriefing(newB);
      const eData = await fetch("http://localhost:8000/api/google/emails").then((r) => r.json()).catch(() => []);
      setEmails(eData);
    } catch (e) {
      console.error(e);
    } finally {
      setRefreshing(false);
    }
  };

  const handleToggleTask = async (task: Item) => {
    try {
      const nextStatus = task.status === "done" ? "todo" : "done";
      await updateItem(task.id, { status: nextStatus });
      setTasks((prev) => prev.filter((t) => t.id !== task.id));
    } catch (e) {
      console.error(e);
    }
  };

  // Format today's date nicely
  const todayFormatted = new Date().toLocaleDateString("en-US", {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
  });

  return (
    <div>
      {/* Header Banner */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", marginBottom: "28px" }}>
        <div>
          <div style={{ fontSize: "12px", fontWeight: "700", color: "#818cf8", letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: "4px" }}>
            EXECUTIVE DASHBOARD • {todayFormatted}
          </div>
          <h1 style={{ fontSize: "28px", fontWeight: "800", letterSpacing: "-0.03em", color: "#fff" }}>
            Command Center
          </h1>
          <p style={{ color: "var(--text-secondary)", fontSize: "14.5px", marginTop: "2px" }}>
            Real-time morning briefings, autonomous email triage, and active task matrix.
          </p>
        </div>
        <button
          onClick={handleRefreshBriefing}
          disabled={refreshing}
          className="btn-gradient"
          style={{ padding: "10px 22px", fontSize: "13px" }}
        >
          {refreshing ? "✨ Synthesizing Briefing..." : "🔄 Regenerate Briefing"}
        </button>
      </div>

      {/* Voice + Text Omni-Capture Bar */}
      <CaptureBar onItemCaptured={loadData} />

      {/* Grid Layout: Briefing (Left 1.35x) + Tasks & Email Widgets (Right 1x) */}
      <div style={{ display: "grid", gridTemplateColumns: "1.35fr 1fr", gap: "28px" }}>
        {/* Morning Executive Briefing Card */}
        <div className="glass-card" style={{ padding: "28px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "20px", borderBottom: "1px solid var(--border-glass)", paddingBottom: "16px" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
              <span style={{ fontSize: "22px" }}>☀️</span>
              <div>
                <h2 style={{ fontSize: "17px", fontWeight: "800", color: "#fff" }}>Chief-of-Staff Morning Brief</h2>
                <div style={{ fontSize: "11px", color: "var(--text-muted)" }}>Synthesized across Google Calendar, Gmail, and active tasks</div>
              </div>
            </div>
            <span className="badge" style={{ background: "rgba(99, 102, 241, 0.15)", color: "#a5b4fc" }}>
              LIVE
            </span>
          </div>

          {loadingBriefing ? (
            <div style={{ padding: "60px", textAlign: "center", color: "var(--text-muted)" }}>
              Loading today's briefing...
            </div>
          ) : briefing ? (
            <div style={{ fontSize: "14px", lineHeight: "1.8", color: "var(--text-main)" }}>
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{briefing.markdown_content}</ReactMarkdown>
            </div>
          ) : (
            <div style={{ textAlign: "center", padding: "40px", color: "var(--text-muted)" }}>
              No briefing generated yet. Click "Regenerate Briefing" to compile.
            </div>
          )}
        </div>

        {/* Right Column: Focus Queue & Live Gmail Triage */}
        <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
          {/* Priority Focus Action Queue */}
          <div className="glass-card" style={{ padding: "24px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px", borderBottom: "1px solid var(--border-glass)", paddingBottom: "12px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                <span style={{ fontSize: "20px" }}>⚡</span>
                <h3 style={{ fontSize: "16px", fontWeight: "800", color: "#fff" }}>Focus Queue</h3>
              </div>
              <span className="badge badge-task">{tasks.length} Active</span>
            </div>

            {tasks.length === 0 ? (
              <div style={{ padding: "28px", textAlign: "center", color: "var(--text-muted)", fontSize: "13px" }}>
                🎉 All tasks completed for today!
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "10px", maxHeight: "260px", overflowY: "auto" }}>
                {tasks.slice(0, 6).map((task) => (
                  <div
                    key={task.id}
                    style={{
                      padding: "12px 14px",
                      borderRadius: "10px",
                      background: "rgba(14, 20, 32, 0.6)",
                      border: "1px solid var(--border-glass)",
                      display: "flex",
                      alignItems: "center",
                      gap: "12px",
                      transition: "all 0.15s ease",
                    }}
                  >
                    <input
                      type="checkbox"
                      checked={task.status === "done"}
                      onChange={() => handleToggleTask(task)}
                      style={{ cursor: "pointer", accentColor: "var(--accent-primary)", width: "16px", height: "16px" }}
                    />
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ fontSize: "13px", fontWeight: "600", color: "#f8fafc", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        {task.title}
                      </div>
                    </div>
                    <span className={`badge badge-${task.priority}`}>{task.priority}</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Live Gmail Inbox Triage Card */}
          <div className="glass-card" style={{ padding: "24px" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px", borderBottom: "1px solid var(--border-glass)", paddingBottom: "12px" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
                <span style={{ fontSize: "20px" }}>📬</span>
                <h3 style={{ fontSize: "16px", fontWeight: "800", color: "#fff" }}>Live Gmail Triage</h3>
              </div>
              <span className="badge badge-note">{emails.length} Unread</span>
            </div>

            {emails.length === 0 ? (
              <div style={{ padding: "28px", textAlign: "center", color: "var(--text-muted)", fontSize: "13px" }}>
                ✨ Inbox zero! No unread emails.
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "10px", maxHeight: "360px", overflowY: "auto" }}>
                {emails.map((em) => (
                  <div
                    key={em.id}
                    style={{
                      padding: "14px",
                      borderRadius: "10px",
                      background: "rgba(14, 20, 32, 0.65)",
                      border: "1px solid var(--border-glass)",
                      display: "flex",
                      flexDirection: "column",
                      gap: "6px",
                      transition: "all 0.2s ease",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "6px" }}>
                      <span style={{ fontSize: "11.5px", color: "var(--text-muted)", maxWidth: "160px", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", fontWeight: "500" }}>
                        {em.sender.replace(/<.*>/, "").replace(/"/g, "").trim()}
                      </span>
                      <div style={{ display: "flex", gap: "4px" }}>
                        <span
                          style={{
                            fontSize: "10px",
                            fontWeight: "700",
                            padding: "2px 7px",
                            borderRadius: "4px",
                            background: "rgba(255,255,255,0.05)",
                            color: em.tag_color || "#818cf8",
                            border: `1px solid ${em.tag_color}45`,
                          }}
                        >
                          {em.tag}
                        </span>
                        <span
                          style={{
                            fontSize: "10px",
                            fontWeight: "700",
                            padding: "2px 7px",
                            borderRadius: "4px",
                            textTransform: "uppercase",
                            background: em.urgency === "urgent" ? "rgba(239, 68, 68, 0.2)" : em.urgency === "important" ? "rgba(245, 158, 11, 0.2)" : "rgba(100, 116, 139, 0.2)",
                            color: em.urgency === "urgent" ? "#fca5a5" : em.urgency === "important" ? "#fcd34d" : "#cbd5e1",
                          }}
                        >
                          {em.urgency}
                        </span>
                      </div>
                    </div>
                    <div style={{ fontSize: "13px", fontWeight: "700", color: "#f8fafc" }}>
                      {em.subject}
                    </div>
                    <p style={{ fontSize: "11.5px", color: "var(--text-secondary)", lineHeight: "1.4" }}>
                      {em.snippet.slice(0, 110)}...
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
