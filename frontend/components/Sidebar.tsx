"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

export default function Sidebar() {
  const pathname = usePathname();
  const [googleConnected, setGoogleConnected] = useState(false);

  useEffect(() => {
    fetch("http://localhost:8000/api/google/status")
      .then((res) => res.json())
      .then((data) => setGoogleConnected(data.connected))
      .catch(() => setGoogleConnected(false));
  }, []);

  const navItems = [
    { name: "Command Center", href: "/", icon: "☀️", desc: "Executive Brief & Hub" },
    { name: "Prioritized Tasks", href: "/tasks", icon: "⚡", desc: "Execution Matrix" },
    { name: "Knowledge Notes", href: "/notes", icon: "🧠", desc: "Semantic Vector Memory" },
    { name: "Agent & Tools", href: "/agent", icon: "🤖", desc: "LangGraph Copilot" },
  ];

  return (
    <aside className="sidebar-container">
      {/* Brand Header */}
      <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "36px" }}>
        <div
          style={{
            width: "40px",
            height: "40px",
            borderRadius: "12px",
            background: "linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #06b6d4 100%)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontWeight: "800",
            fontSize: "20px",
            color: "#fff",
            boxShadow: "0 0 20px rgba(99, 102, 241, 0.45)",
          }}
        >
          ✦
        </div>
        <div>
          <h1 style={{ fontSize: "17px", fontWeight: "800", letterSpacing: "-0.03em", color: "#fff" }}>
            NexusBrain
          </h1>
          <p style={{ fontSize: "11px", color: "var(--text-muted)", display: "flex", alignItems: "center", gap: "6px" }}>
            <span className="pulse-indicator"></span> Hybrid SLM Agent
          </p>
        </div>
      </div>

      {/* Navigation Menu */}
      <nav style={{ display: "flex", flexDirection: "column", gap: "8px", flex: 1 }}>
        {navItems.map((item) => {
          const isActive = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "14px",
                padding: "12px 14px",
                borderRadius: "12px",
                textDecoration: "none",
                color: isActive ? "#fff" : "var(--text-secondary)",
                background: isActive ? "linear-gradient(135deg, rgba(99, 102, 241, 0.2) 0%, rgba(139, 92, 246, 0.1) 100%)" : "transparent",
                border: isActive ? "1px solid rgba(99, 102, 241, 0.4)" : "1px solid transparent",
                boxShadow: isActive ? "0 4px 16px rgba(99, 102, 241, 0.2)" : "none",
                transition: "all 0.2s cubic-bezier(0.4, 0, 0.2, 1)",
              }}
            >
              <span style={{ fontSize: "19px" }}>{item.icon}</span>
              <div>
                <div style={{ fontSize: "13.5px", fontWeight: isActive ? "700" : "500", color: isActive ? "#fff" : "var(--text-secondary)" }}>
                  {item.name}
                </div>
                <div style={{ fontSize: "10.5px", color: "var(--text-muted)", marginTop: "1px" }}>{item.desc}</div>
              </div>
            </Link>
          );
        })}
      </nav>

      {/* Connected Services & User Widget */}
      <div
        style={{
          padding: "14px",
          borderRadius: "12px",
          background: "rgba(14, 20, 32, 0.7)",
          border: "1px solid var(--border-glass)",
          display: "flex",
          flexDirection: "column",
          gap: "8px",
          fontSize: "11.5px",
        }}
      >
        <div style={{ fontWeight: "700", color: "var(--text-secondary)", letterSpacing: "0.02em" }}>SYSTEM STATUS</div>
        <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)" }}>
          <span>Google Sync:</span>
          <span style={{ color: googleConnected ? "#34d399" : "#f59e0b", fontWeight: "700" }}>
            {googleConnected ? "🟢 Active" : "🟡 Standby"}
          </span>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)" }}>
          <span>Local SLM:</span> <span style={{ color: "#818cf8", fontWeight: "600" }}>Ollama 2-4B</span>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)" }}>
          <span>Cloud Tier:</span> <span style={{ color: "#c084fc", fontWeight: "600" }}>Gemini 2.0</span>
        </div>
      </div>
    </aside>
  );
}
