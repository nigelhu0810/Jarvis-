import type { Message } from "../types/chat";

interface Props {
  message: Message;
}

export default function ChatMessage({ message }: Props) {
  return (
    <div className={`message-row ${message.role}`}>
      <div className="message-bubble">
        <div className="message-role">
          {message.role === "user" ? "YOU" : "JARVIS"}
        </div>

        <div className="message-content">
          {message.content}
        </div>
      </div>
    </div>
  );
}