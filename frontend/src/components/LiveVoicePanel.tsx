import { useState } from "react";
import { useLiveVoice } from "../hooks/useLiveVoice";


interface LiveVoicePanelProps {
    conversationId: number;
    onClose: () => void;
}


export function LiveVoicePanel({
    conversationId,
    onClose
}: LiveVoicePanelProps) {

    const [learnFromVoice, setLearnFromVoice] =
        useState(false);

    const {
        status,
        error,
        notice,
        sessionId,
        audioRef,

        userTranscript,
        assistantTranscript,

        reasoning,
        saving,
        pendingArchive,

        startSession,
        endSession,
        retryArchive,
        discardArchive

    } = useLiveVoice(conversationId);


    return (

        <section className="live-panel">

            {/* Header */}

            <header className="live-header">

                <div>
                    <h1>J.A.R.V.I.S.</h1>
                    <p>Live Voice Interface</p>
                </div>

                <button
                    onClick={onClose}
                    disabled={
                        status !== "idle"
                        || saving
                        || pendingArchive !== null
                    }
                >
                    Return to chat
                </button>

            </header>


            <div className="live-core-container">

                {/* Central JARVIS orb */}

                <div className={`live-orb ${status}`}>

                    <div className="orb-ring outer" />

                    <div className="orb-ring middle" />

                    <div className="orb-ring inner" />

                    <div className="orb-center">
                        <span>J.A.R.V.I.S.</span>
                    </div>

                </div>


                {/* Connection status */}

                <p className="live-status">

                    {status === "idle"
                        && "Standby"}

                    {status === "connecting"
                        && "Establishing connection..."}

                    {status === "connected"
                        && "Live voice active"}

                    {status === "closing"
                        && "Closing connection..."}

                </p>


                {/* Backend reasoning status */}

                {reasoning && (
                    <p className="live-reasoning">
                        Consulting intelligence core...
                    </p>
                )}


                {/* Session information */}

                {sessionId && (
                    <small className="live-session-id">
                        Session: {sessionId}
                    </small>
                )}


                {/* Errors and notifications */}

                {error && (
                    <div className="error-banner">
                        {error}
                    </div>
                )}

                {notice && (
                    <p className="live-notice">
                        {notice}
                    </p>
                )}


                {/* Incoming WebRTC audio */}

                <audio
                    ref={audioRef}
                    autoPlay
                />


                {/* Live conversation transcripts */}

                <div className="live-transcripts">

                    <div className="live-transcript-card">

                        <h3>Your transcript</h3>

                        <p>
                            {userTranscript
                                || "Waiting for speech..."}
                        </p>

                    </div>


                    <div className="live-transcript-card">

                        <h3>JARVIS</h3>

                        <p>
                            {assistantTranscript
                                || "Waiting for response..."}
                        </p>

                    </div>

                </div>


                {/* Optional personal memory learning */}

                <label className="live-memory-option">

                    <input
                        type="checkbox"
                        checked={learnFromVoice}
                        disabled={
                            status !== "idle"
                            || saving
                            || pendingArchive !== null
                        }
                        onChange={event =>
                            setLearnFromVoice(
                                event.target.checked
                            )
                        }
                    />

                    Learn personal memories from this voice session

                </label>


                {/* Session controls */}

                <div className="live-actions">

                    {status === "idle" ? (

                        <button
                            onClick={() =>
                                void startSession(learnFromVoice)
                            }
                            disabled={
                                saving
                                || pendingArchive !== null
                            }
                        >
                            Start live session
                        </button>

                    ) : (

                        <button
                            onClick={endSession}
                            disabled={status === "closing"}
                        >
                            {status === "connecting"
                                ? "Cancel connection"
                                : "End live session"}
                        </button>

                    )}

                </div>


                {/* Transcript saving status */}

                {saving && (
                    <p className="live-notice">
                        Saving conversation transcript...
                    </p>
                )}


                {/* Unsaved transcript recovery */}

                {pendingArchive && !saving && (

                    <div className="live-actions">

                        <button onClick={retryArchive}>
                            Save transcript
                        </button>

                        <button onClick={discardArchive}>
                            Discard unsaved transcript
                        </button>

                    </div>

                )}


                {/* Privacy and session notice */}

                <p className="live-disclaimer">

                    AI-generated voice.
                    Microphone audio is transmitted to OpenAI
                    during active sessions.
                    End the session when finished.

                </p>

            </div>

        </section>
    );
}