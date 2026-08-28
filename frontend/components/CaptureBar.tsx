"use client";

import { useEffect, useRef, useState } from "react";
import { captureItem, CaptureResponse } from "@/lib/api";

export default function CaptureBar({ onItemCaptured }: { onItemCaptured?: () => void }) {
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [lastCapture, setLastCapture] = useState<CaptureResponse | null>(null);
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
            setText(transcript);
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

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim() || loading) return;

    if (isListening && recognitionRef.current) {
      recognitionRef.current.stop();
      setIsListening(false);
    }

    try {
      setLoading(true);
      const res = await captureItem(text.trim(), "voice_or_web");
      setLastCapture(res);
      setText("");
      if (onItemCaptured) onItemCaptured();
      setTimeout(() => setLastCapture(null), 5000);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ marginBottom: "32px" }}>
      <form onSubmit={handleSubmit} style={{ position: "relative", display: "flex", alignItems: "center" }}>
        <input
          type="text"
          className="input-glow"
          placeholder={
            isListening
              ? "🎙️ Listening to voice... Speak your thought, task, or meeting command..."
              : "⚡ Omni-Capture Bar (Type or click 🎙️ to speak: 'Deploy redis cache', 'Schedule sync with Rohan')..."
          }
          value={text}
          onChange={(e) => setText(e.target.value)}
          disabled={loading}
          style={{
            paddingRight: "165px",
            background: isListening ? "rgba(239, 68, 68, 0.08)" : undefined,
            borderColor: isListening ? "rgba(239, 68, 68, 0.6)" : undefined,
          }}
        />

        {/* Controls inside input */}
        <div style={{ position: "absolute", right: "8px", display: "flex", alignItems: "center", gap: "8px" }}>
          {/* Audio wave visualizer when listening */}
          {isListening && (
            <div style={{ display: "flex", alignItems: "center", gap: "3px", marginRight: "4px" }}>
              <span className="wave-bar" style={{ animationDelay: "0.1s" }}></span>
              <span className="wave-bar" style={{ animationDelay: "0.3s" }}></span>
              <span className="wave-bar" style={{ animationDelay: "0.2s" }}></span>
              <span className="wave-bar" style={{ animationDelay: "0.4s" }}></span>
            </div>
          )}

          {/* Microphone Button */}
          {voiceSupported && (
            <button
              type="button"
              onClick={toggleVoiceRecording}
              title={isListening ? "Stop voice listening" : "Click to speak with voice"}
              style={{
                width: "36px",
                height: "36px",
                borderRadius: "10px",
                border: isListening ? "1px solid #ef4444" : "1px solid var(--border-glass)",
                background: isListening ? "#ef4444" : "rgba(255, 255, 255, 0.06)",
                color: "#fff",
                cursor: "pointer",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: "16px",
                transition: "all 0.2s ease",
              }}
            >
              🎙️
            </button>
          )}

          {/* Submit Button */}
          <button
            type="submit"
            disabled={loading || !text.trim()}
            className="btn-gradient"
            style={{
              padding: "0 16px",
              height: "36px",
              fontSize: "13px",
            }}
          >
            {loading ? "Routing..." : "✦ Capture"}
          </button>
        </div>
      </form>

      {/* Quick Example Chips */}
      <div style={{ display: "flex", alignItems: "center", gap: "10px", marginTop: "10px", fontSize: "11.5px", color: "var(--text-muted)" }}>
        <span style={{ fontWeight: "600" }}>Try:</span>
        <button
          type="button"
          onClick={() => setText("Deploy Redis caching index by tomorrow evening (urgent)")}
          style={{ background: "transparent", border: "none", color: "#818cf8", cursor: "pointer", fontSize: "11.5px" }}
        >
          ⚡ Urgent Task
        </button>
        <span>•</span>
        <button
          type="button"
          onClick={() => setText("Idea: Build a local neural search engine over code diffs with AST extraction")}
          style={{ background: "transparent", border: "none", color: "#fbbf24", cursor: "pointer", fontSize: "11.5px" }}
        >
          💡 New Idea
        </button>
        <span>•</span>
        <button
          type="button"
          onClick={() => setText("Schedule a 30-minute sync with Rohan tomorrow at 3pm")}
          style={{ background: "transparent", border: "none", color: "#34d399", cursor: "pointer", fontSize: "11.5px" }}
        >
          📅 Meeting
        </button>
      </div>

      {/* Real-time Classification Toast */}
      {lastCapture && (
        <div
          style={{
            marginTop: "12px",
            padding: "10px 16px",
            borderRadius: "10px",
            background: "linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(139, 92, 246, 0.1) 100%)",
            border: "1px solid rgba(99, 102, 241, 0.4)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            fontSize: "13px",
            boxShadow: "0 4px 16px rgba(0,0,0,0.2)",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <span className={`badge badge-${lastCapture.item_type || "note"}`}>
              {lastCapture.intent}
            </span>
            <span style={{ color: "#f8fafc", fontWeight: "500" }}>{lastCapture.message}</span>
          </div>
          <span style={{ fontSize: "11px", color: "var(--text-muted)" }}>
            ⚡ Local SLM Engine (&lt;50ms)
          </span>
        </div>
      )}
    </div>
  );
}
