import { useEffect, useRef } from "react";
import type { Message } from "../types/chat";
import ChatMessage from "./ChatMessage";

interface Props {
  messages: Message[];
  sending: boolean;
}

export default function ChatWindow({
  messages,
  sending,
}: Props) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const container = containerRef.current;

    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }, [messages, sending]);

  return (
    <div className="chat-window" ref={containerRef}>
      {messages.length === 0 && !sending && (
        <div className="empty-chat">
          <h2>How may I assist you, sir?</h2>
          <p>Start a conversation with JARVIS.</p>
        </div>
      )}

      {messages.map((message) => (
        <ChatMessage
          key={message.id}
          message={message}
        />
      ))}

      {sending && (
        <div className="thinking">
          JARVIS is thinking...
        </div>
      )}
    </div>
  );
}