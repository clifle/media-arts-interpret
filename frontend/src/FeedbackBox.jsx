import React, { useState } from "react";
import { sendFeedback, submitEnabled } from "./submit.js";

// A small feedback box. `context` describes what the feedback concerns (saved
// alongside the message). Renders nothing if the submission Worker is not
// configured (VITE_SUBMIT_API unset), so the static site degrades gracefully.
export default function FeedbackBox({ context, compact = false }) {
  if (!submitEnabled()) return null;

  const [open, setOpen] = useState(false);
  const [rating, setRating] = useState("");
  const [message, setMessage] = useState("");
  const [status, setStatus] = useState(""); // "", "sending", "done", "error:…"

  async function submit() {
    if (!message.trim()) return;
    setStatus("sending");
    try {
      await sendFeedback({ context, rating, message: message.trim() });
      setStatus("done");
      setMessage("");
    } catch (e) {
      setStatus("error:" + (e.message || "failed"));
    }
  }

  if (!open) {
    return (
      <button className="fb-toggle" onClick={() => setOpen(true)} title="Send feedback on this">
        💬 Feedback
      </button>
    );
  }

  return (
    <div className={"fb-box" + (compact ? " compact" : "")}>
      <div className="fb-head">
        <span>Feedback <span className="muted">· {context}</span></span>
        <button className="fb-x" onClick={() => setOpen(false)} aria-label="Close">×</button>
      </div>
      {status === "done" ? (
        <div className="fb-done">Thank you — your feedback was saved.</div>
      ) : (
        <>
          <div className="fb-rate">
            {["👍 helpful", "👎 not helpful", "⚠︎ inaccurate"].map((r) => (
              <button
                key={r}
                className={"fb-chip" + (rating === r ? " on" : "")}
                onClick={() => setRating(rating === r ? "" : r)}
              >
                {r}
              </button>
            ))}
          </div>
          <textarea
            className="fb-text"
            rows={compact ? 2 : 3}
            placeholder="What worked, what is wrong, what is missing?"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
          />
          {/* honeypot: hidden from humans, bots fill it and get dropped */}
          <input className="fb-hp" tabIndex={-1} autoComplete="off" aria-hidden="true"
                 onChange={() => {}} />
          <div className="fb-actions">
            <button className="gen-btn" onClick={submit} disabled={status === "sending" || !message.trim()}>
              {status === "sending" ? "Sending…" : "Send feedback"}
            </button>
            {status.startsWith("error") && (
              <span className="gate-err">{status.slice(6)}</span>
            )}
          </div>
        </>
      )}
    </div>
  );
}
