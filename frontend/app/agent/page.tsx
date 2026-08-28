"use client";

import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { executeAction, sendAgentChat } from "@/lib/api";

interface Message {
  sender: "user" | "agent";
  text: string;
  actions?: Array<{ name: string; arguments: Record<string, any> }>;
  memories?: Array<{ text: string; score: number; item_type: string }>;
}

export default function AgentPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      sender: "agent",
      text: "👋 Hello Ratan! I am **NexusBrain**, your autonomous Chief-of-Staff with live **Google Calendar & Gmail** sync.\n\nYou can speak with 🎙️ or type to schedule meetings, draft emails, query your semantic memories, or organize tasks. How can I assist you right now?",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [executedActions, setExecutedActions] = useState<Record<string, string>>({});
  const [isListening, setIsListening] = useState(false);
  const [voiceSupported, setVoiceSupported] = useState(true);
  const recognitionRef = useRef<any>(null);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const SpeechRecognition =
        (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
      if (SpeechRecognition) {
        const recognition = new SpeechRecognition();
        recognition.continuous = true;
        recognition.interimResults = true;
        recognition.lang = "en-US";

        recognition.onresult = (event: any) => {
          let transcript = "";
          for (let i = event.resultIndex; i < event.results.length; i++) {
            transcript += event.results[i][0].transcript;
          }
          if (transcript) {
            setInput(transcript);
          }
        };

        recognition.onerror = () => setIsListening(false);
        recognition.onend = () => setIsListening(false);
        recognitionRef.current = recognition;
      } else {
        setVoiceSupported(false);
      }
    }
  }, []);

  const toggleVoiceRecording = () => {
    if (!recognitionRef.current) {
      alert("Voice input is not supported in this browser. Please use Google Chrome or Safari.");
      return;
    }
    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      try {
        recognitionRef.current.start();
        setIsListening(true);
      } catch (err) {
        console.error("Speech error:", err);
      }
    }
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    if (isListening && recognitionRef.current) {
      recognitionRef.current.stop();
      setIsListening(false);
    }

    const userMsg = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { sender: "user", text: userMsg }]);

    try {
      setLoading(true);
      const res = await sendAgentChat(userMsg);
      setMessages((prev) => [
        ...prev,
        {
          sender: "agent",
          text: res.response,
          actions: res.proposed_actions,
          memories: res.context_memories,
        },
      ]);
    } catch (err) {
      console.error(err);
      setMessages((prev) => [
        ...prev,
        { sender: "agent", text: "⚠️ Error processing agent reasoning. Please check backend connection." },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmAction = async (action: { name: string; arguments: Record<string, any> }) => {
    const key = `${action.name}_${JSON.stringify(action.arguments)}`;
    try {
      const res = await executeAction(action.name, action.arguments);
      const msg = res?.result?.message || "Action executed successfully!";
      setExecutedActions((prev) => ({ ...prev, [key]: msg }));
    } catch (e: any) {
      console.error(e);
      alert("Failed to execute action: " + (e.message || "Unknown error"));
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "calc(100vh - 72px)" }}>
      {/* Header */}
      <div style={{ marginBottom: "20px" }}>
        <div style={{ fontSize: "12px", fontWeight: "700", color: "#818cf8", letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: "4px" }}>
          AUTONOMOUS MULTI-TOOL ENGINE
        </div>
        <h1 style={{ fontSize: "28px", fontWeight: "800", letterSpacing: "-0.03em", color: "#fff" }}>
          LangGraph Copilot
        </h1>
        <p style={{ color: "var(--text-secondary)", fontSize: "14px", marginTop: "2px" }}>
          Frontier reasoning with Gemini 2.0, vector memory recall, and live Google Calendar &amp; Gmail execution.
        </p>
      </div>

      {/* Messages Thread */}
      <div
        className="glass-card"
        style={{
          flex: 1,
          padding: "24px",
          overflowY: "auto",
          display: "flex",
          flexDirection: "column",
          gap: "20px",
          marginBottom: "20px",
        }}
      >
        {messages.map((m, idx) => (
          <div
            key={idx}
            style={{
              alignSelf: m.sender === "user" ? "flex-end" : "flex-start",
              maxWidth: "75%",
              display: "flex",
              flexDirection: "column",
              gap: "10px",
            }}
          >
            <div
              style={{
                padding: "14px 18px",
                borderRadius: m.sender === "user" ? "14px 14px 4px 14px" : "14px 14px 14px 4px",
                background: m.sender === "user" ? "var(--grad-primary)" : "rgba(14, 20, 32, 0.8)",
                border: "1px solid var(--border-glass)",
                fontSize: "14px",
                lineHeight: "1.7",
                color: "#fff",
                boxShadow: m.sender === "user" ? "0 4px 18px rgba(99, 102, 241, 0.3)" : "0 4px 16px rgba(0, 0, 0, 0.3)",
              }}
            >
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.text}</ReactMarkdown>
            </div>

            {/* Tool Confirmation Guardrail Card */}
            {m.actions && m.actions.length > 0 && (
              <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
                {m.actions.map((act, actIdx) => {
                  const key = `${act.name}_${JSON.stringify(act.arguments)}`;
                  const resultMsg = executedActions[key];
                  return (
                    <div
                      key={actIdx}
                      style={{
                        padding: "16px 18px",
                        borderRadius: "12px",
                        background: "rgba(245, 158, 11, 0.12)",
                        border: "1px solid rgba(245, 158, 11, 0.4)",
                        fontSize: "13px",
                      }}
                    >
                      <div style={{ fontWeight: "800", color: "#fbbf24", marginBottom: "8px", display: "flex", alignItems: "center", gap: "6px" }}>
                        🛡️ Human-in-the-Loop Confirmation Required
                      </div>
                      <div style={{ color: "var(--text-secondary)", marginBottom: "10px", fontFamily: "monospace" }}>
                        Tool: <strong style={{ color: "#fff" }}>{act.name}</strong>
                        <pre style={{ marginTop: "8px", fontSize: "12px", whiteSpace: "pre-wrap", background: "rgba(0,0,0,0.4)", padding: "10px", borderRadius: "8px", border: "1px solid rgba(255,255,255,0.06)" }}>
                          {JSON.stringify(act.arguments, null, 2)}
                        </pre>
                      </div>
                      {resultMsg ? (
                        <div style={{ color: "#34d399", fontWeight: "700", display: "flex", alignItems: "center", gap: "6px" }}>
                          ✅ {resultMsg}
                        </div>
                      ) : (
                        <div style={{ display: "flex", gap: "10px" }}>
                          <button
                            onClick={() => handleConfirmAction(act)}
                            className="btn-gradient"
                            style={{ padding: "8px 18px", fontSize: "12.5px", background: "linear-gradient(135deg, #10b981 0%, #059669 100%)" }}
                          >
                            ✅ Confirm &amp; Execute
                          </button>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Voice + Text Chat Input Bar */}
      <form onSubmit={handleSend} style={{ display: "flex", gap: "12px", alignItems: "center" }}>
        <div style={{ position: "relative", flex: 1 }}>
          <input
            type="text"
            className="input-glow"
            placeholder={
              isListening
                ? "🎙️ Listening... Speak your command to NexusBrain..."
                : "Ask NexusBrain (Type or click 🎙️ to speak: 'Schedule 45min meeting with Rohan', 'Draft email to team')..."
            }
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={loading}
            style={{
              paddingRight: "55px",
              background: isListening ? "rgba(239, 68, 68, 0.08)" : undefined,
              borderColor: isListening ? "rgba(239, 68, 68, 0.6)" : undefined,
            }}
          />
          {voiceSupported && (
            <button
              type="button"
              onClick={toggleVoiceRecording}
              title={isListening ? "Stop voice listening" : "Click to speak to agent"}
              style={{
                position: "absolute",
                right: "8px",
                top: "8px",
                bottom: "8px",
                width: "36px",
                borderRadius: "8px",
                border: isListening ? "1px solid #ef4444" : "1px solid var(--border-glass)",
                background: isListening ? "#ef4444" : "rgba(255, 255, 255, 0.06)",
                color: "#fff",
                cursor: "pointer",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: "15px",
                transition: "all 0.2s ease",
              }}
            >
              🎙️
            </button>
          )}
        </div>
        <button type="submit" disabled={loading || !input.trim()} className="btn-gradient" style={{ padding: "0 26px", height: "48px" }}>
          {loading ? "Reasoning..." : "Send"}
        </button>
      </form>
    </div>
  );
}
