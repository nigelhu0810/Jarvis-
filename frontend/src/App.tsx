import { useEffect, useState } from "react";

import { useChat } from "./hooks/useChat";
import { getHealth } from "./services/api";
import type { HealthResponse } from "./services/api";

import ChatWindow from "./components/ChatWindow";
import ChatInput from "./components/ChatInput";
import ConversationSidebar from "./components/ConversationSidebar";

import "./App.css";

function App() {
  const {
    conversations,
    activeConversation,
    busy,
    error,
    selectConversation,
    newConversation,
    submitMessage,
    cancelMessage,
    pending,
  } = useChat();

  const [health, setHealth] =
    useState<HealthResponse | null>(null);

  const [healthChecked, setHealthChecked] =
    useState(false);

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth(null))
      .finally(() => setHealthChecked(true));
  }, []);

  return (
    <div className="app">
      <ConversationSidebar
        conversations={conversations}
        activeId={activeConversation?.id ?? null}
        disabled={busy !== null}
        onSelect={selectConversation}
        onNew={newConversation}
      />

      <main className="main-panel">
        <header className="chat-header">
          <h2>
            {activeConversation?.title ?? "JARVIS"}
          </h2>

          <div className="system-status">
            {!healthChecked ? (
              <span>Checking system...</span>
            ) : health ? (
              <>
                <span>Backend: {health.status}</span>
                <span>Database: {health.database}</span>
              </>
            ) : (
              <span>Backend unavailable</span>
            )}
          </div>
        </header>

        {error && (
          <div className="error-banner">
            {error}
          </div>
        )}

        {activeConversation ? (
          <>
            <ChatWindow
              messages={activeConversation.messages}
              pending={pending}
              sending={busy === "sending"}
            />
            {busy === "sending" && (
              <div className="generation-controls">
                <button 
                  className="stop-button"
                  onClick={cancelMessage}>
                  Stop generation
                </button>
              </div>
            )}
            <ChatInput
              key={activeConversation.id}
              onSend={submitMessage}
              disabled={busy !== null}
            />
          </>
        ) : (
          <div className="empty-chat">
            <h1>J.A.R.V.I.S.</h1>

            <p>
              {busy === "loading"
                ? "Initializing conversations..."
                : "Create a conversation to get started."}
            </p>

            <button
              onClick={newConversation}
              disabled={busy !== null}
            >
              Start conversation
            </button>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;