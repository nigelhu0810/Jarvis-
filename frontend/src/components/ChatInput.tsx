import { useState } from "react";
import type { FormEvent } from "react";

interface Props {
  onSend: (message: string) => Promise<boolean>;
  disabled: boolean;
}

export default function ChatInput({
  onSend,
  disabled,
}: Props) {
  const [message, setMessage] = useState("");

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    const content = message.trim();

    if (!content || disabled) return;

    const success = await onSend(content);

    if (success) {
      setMessage("");
    }
  }

  return (
    <form
      className="chat-input"
      onSubmit={handleSubmit}
    >
      <textarea
        value={message}
        onChange={(event) =>
          setMessage(event.target.value)
        }
        placeholder="Message JARVIS..."
        disabled={disabled}
        maxLength={10000}
        rows={2}
      />

      <button
        type="submit"
        disabled={disabled || !message.trim()}
      >
        Send
      </button>
    </form>
  );
}