import { useEffect, useRef } from "react";

import type {
    Message,
    PendingExchange,
} from "../types/chat";

import ChatMessage from "./ChatMessage";

interface Props {
    messages: Message[];
    pending: PendingExchange | null;
    sending: boolean;
}

export default function ChatWindow({
    messages,
    pending,
    sending,
}: Props) {

    const containerRef =
        useRef<HTMLDivElement>(null);

    useEffect(() => {

        const container = containerRef.current;

        if (container) {
            container.scrollTop = container.scrollHeight;
        }

    }, [messages, pending, sending]);

    return (
        <div className="chat-window" ref={containerRef}>

            {messages.length === 0 && !pending && !sending && (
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

            {pending && (
                <>
                    <ChatMessage
                        message={{
                            role: "user",
                            content: pending.user,
                        }}
                    />

                    {pending.reply ? (
                        <ChatMessage
                            message={{
                                role: "assistant",
                                content: pending.reply,
                            }}
                        />
                    ) : (
                        <div className="thinking">
                            JARVIS is thinking...
                        </div>
                    )}
                </>
            )}

        </div>
    );
}