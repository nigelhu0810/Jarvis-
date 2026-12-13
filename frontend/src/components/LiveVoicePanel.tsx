import { useLiveVoice } from "../hooks/useLiveVoice";


interface LiveVoicePanelProps {
    onClose: () => void;
}


export function LiveVoicePanel({
    onClose
}: LiveVoicePanelProps) {

    const {
        status,
        error,
        notice,
        sessionId,
        audioRef,
        startSession,
        endSession
    } = useLiveVoice();


    return (

        <section className="live-panel">

            <header className="live-header">

                <div>

                    <h1>J.A.R.V.I.S.</h1>

                    <p>Live Voice Interface</p>

                </div>

                <button
                    onClick={onClose}
                    disabled={status !== "idle"}
                >
                    Return to chat
                </button>

            </header>


            <div className="live-core-container">

                <div
                    className={`live-orb ${status}`}
                >

                    <div className="orb-ring outer" />

                    <div className="orb-ring middle" />

                    <div className="orb-ring inner" />

                    <div className="orb-center">

                        <span>J.A.R.V.I.S.</span>

                    </div>

                </div>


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


                {sessionId && (

                    <small className="live-session-id">
                        Session: {sessionId}
                    </small>

                )}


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


                <audio
                    ref={audioRef}
                    autoPlay
                />


                <div className="live-actions">

                    {status === "idle" ? (

                        <button
                            onClick={() =>
                                void startSession()
                            }
                        >
                            Start live session
                        </button>

                    ) : (

                        <button
                            onClick={endSession}
                            disabled={
                                status === "closing"
                            }
                        >
                            {status === "connecting"
                                ? "Cancel connection"
                                : "End live session"}
                        </button>

                    )}

                </div>


                <p className="live-disclaimer">

                    AI-generated voice.
                    Microphone audio is transmitted
                    to OpenAI during active sessions.
                    End the session when finished.

                </p>

            </div>

        </section>
    );
}