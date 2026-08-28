"use client";

import { useEffect, useState } from "react";
import CaptureBar from "@/components/CaptureBar";
import { Item, deleteItem, fetchItems, updateItem } from "@/lib/api";

export default function TasksPage() {
  const [tasks, setTasks] = useState<Item[]>([]);
  const [filterPriority, setFilterPriority] = useState<string>("all");
  const [loading, setLoading] = useState(true);

  const loadTasks = async () => {
    try {
      setLoading(true);
      const params: any = { item_type: "task" };
      if (filterPriority !== "all") params.priority = filterPriority;
      const data = await fetchItems(params);
      setTasks(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTasks();
  }, [filterPriority]);

  const handleUpdateStatus = async (id: number, status: "todo" | "in_progress" | "done") => {
    try {
      await updateItem(id, { status });
      setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, status } : t)));
    } catch (e) {
      console.error(e);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await deleteItem(id);
      setTasks((prev) => prev.filter((t) => t.id !== id));
    } catch (e) {
      console.error(e);
    }
  };

  const todoTasks = tasks.filter((t) => t.status === "todo");
  const inProgressTasks = tasks.filter((t) => t.status === "in_progress");
  const doneTasks = tasks.filter((t) => t.status === "done");

  return (
    <div>
      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", marginBottom: "28px" }}>
        <div>
          <div style={{ fontSize: "12px", fontWeight: "700", color: "#818cf8", letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: "4px" }}>
            EXECUTION MATRIX
          </div>
          <h1 style={{ fontSize: "28px", fontWeight: "800", letterSpacing: "-0.03em", color: "#fff" }}>
            Prioritized Tasks
          </h1>
          <p style={{ color: "var(--text-secondary)", fontSize: "14.5px", marginTop: "2px" }}>
            Auto-categorized by Local SLM into high-velocity execution queues.
          </p>
        </div>

        {/* Priority Filter Tabs */}
        <div style={{ display: "flex", gap: "6px", background: "rgba(14, 20, 32, 0.7)", padding: "4px", borderRadius: "10px", border: "1px solid var(--border-glass)" }}>
          {["all", "urgent", "high", "medium", "low"].map((p) => (
            <button
              key={p}
              onClick={() => setFilterPriority(p)}
              style={{
                padding: "6px 14px",
                borderRadius: "8px",
                border: "none",
                background: filterPriority === p ? "var(--grad-primary)" : "transparent",
                color: filterPriority === p ? "#fff" : "var(--text-secondary)",
                fontSize: "12px",
                fontWeight: "700",
                cursor: "pointer",
                textTransform: "capitalize",
                transition: "all 0.15s ease",
              }}
            >
              {p}
            </button>
          ))}
        </div>
      </div>

      <CaptureBar onItemCaptured={loadTasks} />

      {/* 3-Column Kanban Board */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "24px" }}>
        {/* Column: To Do */}
        <div className="glass-card" style={{ padding: "20px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px", paddingBottom: "12px", borderBottom: "1px solid var(--border-glass)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <span style={{ fontSize: "17px" }}>📋</span>
              <h3 style={{ fontSize: "15px", fontWeight: "800", color: "#fff" }}>To Do</h3>
            </div>
            <span className="badge badge-task">{todoTasks.length}</span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "12px", minHeight: "200px" }}>
            {todoTasks.length === 0 ? (
              <div style={{ textAlign: "center", padding: "40px 10px", color: "var(--text-muted)", fontSize: "12.5px" }}>
                No pending tasks. Capture one above!
              </div>
            ) : (
              todoTasks.map((t) => (
                <TaskCard key={t.id} task={t} onMove={handleUpdateStatus} onDelete={handleDelete} />
              ))
            )}
          </div>
        </div>

        {/* Column: In Progress */}
        <div className="glass-card" style={{ padding: "20px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px", paddingBottom: "12px", borderBottom: "1px solid var(--border-glass)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <span style={{ fontSize: "17px" }}>⚡</span>
              <h3 style={{ fontSize: "15px", fontWeight: "800", color: "#fff" }}>In Progress</h3>
            </div>
            <span className="badge badge-idea">{inProgressTasks.length}</span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "12px", minHeight: "200px" }}>
            {inProgressTasks.length === 0 ? (
              <div style={{ textAlign: "center", padding: "40px 10px", color: "var(--text-muted)", fontSize: "12.5px" }}>
                No tasks in progress. Move one here to start deep work.
              </div>
            ) : (
              inProgressTasks.map((t) => (
                <TaskCard key={t.id} task={t} onMove={handleUpdateStatus} onDelete={handleDelete} />
              ))
            )}
          </div>
        </div>

        {/* Column: Completed */}
        <div className="glass-card" style={{ padding: "20px" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px", paddingBottom: "12px", borderBottom: "1px solid var(--border-glass)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
              <span style={{ fontSize: "17px" }}>✅</span>
              <h3 style={{ fontSize: "15px", fontWeight: "800", color: "#fff" }}>Completed</h3>
            </div>
            <span className="badge badge-note">{doneTasks.length}</span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: "12px", minHeight: "200px" }}>
            {doneTasks.length === 0 ? (
              <div style={{ textAlign: "center", padding: "40px 10px", color: "var(--text-muted)", fontSize: "12.5px" }}>
                Completed tasks will show here.
              </div>
            ) : (
              doneTasks.map((t) => (
                <TaskCard key={t.id} task={t} onMove={handleUpdateStatus} onDelete={handleDelete} />
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function TaskCard({
  task,
  onMove,
  onDelete,
}: {
  task: Item;
  onMove: (id: number, status: "todo" | "in_progress" | "done") => void;
  onDelete: (id: number) => void;
}) {
  return (
    <div
      style={{
        padding: "14px",
        borderRadius: "12px",
        background: "rgba(14, 20, 32, 0.75)",
        border: "1px solid var(--border-glass)",
        display: "flex",
        flexDirection: "column",
        gap: "8px",
        boxShadow: "0 4px 12px rgba(0,0,0,0.25)",
        transition: "all 0.2s ease",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "6px" }}>
        <span style={{ fontSize: "13.5px", fontWeight: "700", color: "#f8fafc", lineHeight: "1.4" }}>
          {task.title}
        </span>
        <span className={`badge badge-${task.priority}`}>{task.priority}</span>
      </div>

      {task.content && task.content !== task.title && (
        <p style={{ fontSize: "12px", color: "var(--text-muted)", lineHeight: "1.45" }}>{task.content}</p>
      )}

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "4px", borderTop: "1px solid rgba(255,255,255,0.05)", paddingTop: "8px" }}>
        <div style={{ display: "flex", gap: "6px" }}>
          {task.status !== "todo" && (
            <button
              onClick={() => onMove(task.id, "todo")}
              style={{ fontSize: "10.5px", fontWeight: "600", padding: "3px 8px", cursor: "pointer", background: "rgba(255,255,255,0.05)", color: "var(--text-muted)", border: "1px solid var(--border-glass)", borderRadius: "6px" }}
            >
              To Do
            </button>
          )}
          {task.status !== "in_progress" && (
            <button
              onClick={() => onMove(task.id, "in_progress")}
              style={{ fontSize: "10.5px", fontWeight: "600", padding: "3px 8px", cursor: "pointer", background: "rgba(59, 130, 246, 0.15)", color: "#93c5fd", border: "1px solid rgba(59, 130, 246, 0.3)", borderRadius: "6px" }}
            >
              In Progress
            </button>
          )}
          {task.status !== "done" && (
            <button
              onClick={() => onMove(task.id, "done")}
              style={{ fontSize: "10.5px", fontWeight: "600", padding: "3px 8px", cursor: "pointer", background: "rgba(16, 185, 129, 0.15)", color: "#6ee7b7", border: "1px solid rgba(16, 185, 129, 0.3)", borderRadius: "6px" }}
            >
              Done
            </button>
          )}
        </div>
        <button
          onClick={() => onDelete(task.id)}
          title="Delete task"
          style={{ fontSize: "11px", background: "transparent", border: "none", color: "var(--text-muted)", cursor: "pointer", padding: "2px" }}
        >
          ✕
        </button>
      </div>
    </div>
  );
}
