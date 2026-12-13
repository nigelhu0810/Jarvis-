import { useEffect, useState } from "react";

import { useChat } from "./hooks/useChat";
import { useVoice } from "./hooks/useVoice";
import { getHealth } from "./services/api";
import type { HealthResponse } from "./services/api";
import { MemoryPanel } from "./components/MemoryPanel";

import ChatWindow from "./components/ChatWindow";
import ChatInput from "./components/ChatInput";
import ConversationSidebar from "./components/ConversationSidebar";

import { LiveVoicePanel } from "./components/LiveVoicePanel";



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
    renameConversation,
    deleteConversation,
  } = useChat();
  

  const voice = useVoice(submitMessage);

  const voiceBusy = voice.status !== "idle";

  const [health, setHealth] =
    useState<HealthResponse | null>(null);

  const [healthChecked, setHealthChecked] =
    useState(false);

  const [showMemories, setShowMemories] = useState(false);

  const [showLiveVoice, setShowLiveVoice] = useState(false);

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setHealth(null))
      .finally(() => setHealthChecked(true));
  }, []);

  function handleNewConversation() {

    const title = window.prompt(
        "Enter a conversation name:",
        "New conversation"
    );

    if (title === null) return;

    void newConversation(
        title.trim() || "New conversation"
    );
}
if (showLiveVoice && activeConversation) {

    return (

        <main className="live-screen">

            <LiveVoicePanel

                conversationId={
                    activeConversation.id
                }

                onClose={() => {

                    setShowLiveVoice(false);

                    void selectConversation(
                        activeConversation.id
                    );
                }}

            />

        </main>
    );
}
  if (showMemories) {
    return (
        <main className="memory-screen">
            <MemoryPanel
                onClose={() => setShowMemories(false)}
            />
        </main>
    );
  }

  return (
    <div className="app">
      <ConversationSidebar
        conversations={conversations}
        activeId={activeConversation?.id ?? null}
        disabled={busy !== null || voiceBusy}
        onSelect={selectConversation}
        onNew={handleNewConversation}
        onRename={renameConversation}
        onDelete={deleteConversation}
      />

      <main className="main-panel">
        <header className="chat-header">
          <h2>
            {activeConversation?.title ?? "JARVIS"}
          </h2>
          <button
              className="memory-nav-button"
              disabled={busy !== null || voiceBusy}
              onClick={() => setShowMemories(true)}
          >
              Personal Memory
          </button>

          <button
            className="memory-nav-button"
            disabled={busy !== null || voiceBusy || !activeConversation}
            onClick={() => setShowLiveVoice(true)}
          >
            Live Voice
          </button>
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

        {voice.error && (
          <div className="error-banner">
            {voice.error}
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
            <div className="voice-controls">

              <span className="voice-status">
                {voice.status === "idle" && "Voice ready"}
                {voice.status === "requesting" && "Requesting microphone..."}
                {voice.status === "recording" && "Listening..."}
                {voice.status === "transcribing" && "Transcribing..."}
                {voice.status === "generating" && "Thinking..."}
                {voice.status === "speaking" && "Speaking..."}
              </span>

              {voice.status === "recording" ? (

                <button
                  className = "voice-button recording"
                  onClick={voice.stopRecording}
                  >
                    Stop recording
                  </button>
                
              ) : voice.status === "speaking" ? (
                <button
                  className="voice-button"
                  onClick={voice.stopSpeaking}
                >
                  Stop speaking
                </button>
              ) : (
                <button
                  className="voice-button"
                  onClick={voice.startRecording}
                  disabled={busy !== null || voiceBusy}
                >
                  Start recording
                </button>
              )}

            </div>

            <ChatInput
              key={activeConversation.id}
              onSend={submitMessage}
              disabled={busy !== null || voiceBusy}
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
              onClick={handleNewConversation}
              disabled={busy !== null || voiceBusy}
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