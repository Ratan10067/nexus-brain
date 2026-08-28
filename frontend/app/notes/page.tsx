"use client";

import { useEffect, useState } from "react";
import CaptureBar from "@/components/CaptureBar";
import { Item, deleteItem, fetchItems } from "@/lib/api";

export default function NotesKnowledgePage() {
  const [items, setItems] = useState<Item[]>([]);
  const [search, setSearch] = useState("");
  const [filterType, setFilterType] = useState<string>("all");
  const [loading, setLoading] = useState(true);

  const loadItems = async () => {
    try {
      setLoading(true);
      const params: any = {};
      if (filterType !== "all") params.item_type = filterType;
      if (search.trim()) params.search = search.trim();
      const data = await fetchItems(params);
      setItems(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadItems();
  }, [filterType]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loadItems();
  };

  const handleDelete = async (id: number) => {
    try {
      await deleteItem(id);
      setItems((prev) => prev.filter((i) => i.id !== id));
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div>
      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end", marginBottom: "28px" }}>
        <div>
          <div style={{ fontSize: "12px", fontWeight: "700", color: "#818cf8", letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: "4px" }}>
            LONG-TERM NEURAL MEMORY
          </div>
          <h1 style={{ fontSize: "28px", fontWeight: "800", letterSpacing: "-0.03em", color: "#fff" }}>
            Knowledge Notes
          </h1>
          <p style={{ color: "var(--text-secondary)", fontSize: "14.5px", marginTop: "2px" }}>
            Semantic vector memory indexed with dense PyTorch embeddings in Qdrant.
          </p>
        </div>

        {/* Filter Pills */}
        <div style={{ display: "flex", gap: "6px", background: "rgba(14, 20, 32, 0.7)", padding: "4px", borderRadius: "10px", border: "1px solid var(--border-glass)" }}>
          {["all", "note", "idea", "bookmark"].map((t) => (
            <button
              key={t}
              onClick={() => setFilterType(t)}
              style={{
                padding: "6px 14px",
                borderRadius: "8px",
                border: "none",
                background: filterType === t ? "var(--grad-primary)" : "transparent",
                color: filterType === t ? "#fff" : "var(--text-secondary)",
                fontSize: "12px",
                fontWeight: "700",
                cursor: "pointer",
                textTransform: "capitalize",
                transition: "all 0.15s ease",
              }}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      {/* Semantic Search Bar */}
      <form onSubmit={handleSearchSubmit} style={{ display: "flex", gap: "12px", marginBottom: "24px" }}>
        <input
          type="text"
          className="input-glow"
          placeholder="🔍 Semantic Vector Search (e.g. 'caching architectures', 'compiler optimization', 'health telemetry')..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button type="submit" className="btn-gradient" style={{ padding: "0 24px" }}>
          Neural Search
        </button>
      </form>

      <CaptureBar onItemCaptured={loadItems} />

      {/* Notes Grid */}
      {items.length === 0 ? (
        <div className="glass-card" style={{ padding: "60px", textAlign: "center", color: "var(--text-muted)" }}>
          <div style={{ fontSize: "32px", marginBottom: "12px" }}>🧠</div>
          <h3 style={{ fontSize: "16px", fontWeight: "700", color: "#fff", marginBottom: "4px" }}>No Memories Found</h3>
          <p style={{ fontSize: "13px" }}>Capture a new note or idea above to automatically embed into Qdrant vector memory.</p>
        </div>
      ) : (
        <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(340px, 1fr))", gap: "20px" }}>
          {items.map((item) => (
            <div key={item.id} className="glass-card" style={{ padding: "20px", display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "12px" }}>
                  <span className={`badge badge-${item.item_type}`}>{item.item_type}</span>
                  <span style={{ fontSize: "11px", color: "var(--text-muted)", fontWeight: "500" }}>
                    {new Date(item.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric" })}
                  </span>
                </div>
                <h3 style={{ fontSize: "15px", fontWeight: "800", marginBottom: "8px", color: "#f8fafc", lineHeight: "1.4" }}>
                  {item.title}
                </h3>
                <p style={{ fontSize: "13px", color: "var(--text-secondary)", lineHeight: "1.6" }}>
                  {item.content}
                </p>
              </div>

              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "16px", borderTop: "1px solid var(--border-glass)", paddingTop: "12px" }}>
                <span style={{ fontSize: "11px", color: "var(--text-muted)" }}>Source: {item.source}</span>
                <button
                  onClick={() => handleDelete(item.id)}
                  style={{ background: "transparent", border: "none", color: "var(--text-muted)", cursor: "pointer", fontSize: "11.5px" }}
                >
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
