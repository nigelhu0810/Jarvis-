import {
    useEffect,
    useRef,
    useState
} from "react";

import {
    createLiveSession,
    delegateLiveRequest,
    archiveLiveSession
} from "../services/api";

import type {
    LiveVoiceStatus,
    LiveServerEvent,
    TranscriptFragment,
    LiveArchiveRequest
} from "../types/live";


interface LiveConnection {

    peer: RTCPeerConnection;

    controller: AbortController;

    microphone: MediaStream | null;

    events: RTCDataChannel | null;

    audio: HTMLAudioElement | null;

    timeout: ReturnType<typeof setTimeout> | null;

    conversationId: number;

    sessionId: string | null;

    fragments: TranscriptFragment[];

    seenEventIds: Set<string>;

    delegationController: AbortController | null;

    closing: boolean;

    learn: boolean;

}

function waitForIceGathering(
    peer: RTCPeerConnection
): Promise<void> {

    if (peer.iceGatheringState === "complete") {
        return Promise.resolve();
    }

    return new Promise<void>((resolve, reject) => {

        const timeout = setTimeout(() => {

            peer.removeEventListener(
                "icegatheringstatechange",
                handleState
            );

            reject(
                new Error("ICE gathering timed out.")
            );

        }, 10000);


        function handleState() {

            if (
                peer.iceGatheringState !== "complete"
            ) {
                return;
            }

            clearTimeout(timeout);

            peer.removeEventListener(
                "icegatheringstatechange",
                handleState
            );

            resolve();
        }


        peer.addEventListener(
            "icegatheringstatechange",
            handleState
        );

        handleState();
    });
}

function disposeConnection(
    connection: LiveConnection
) {
    if (connection.timeout !== null) {
        clearTimeout(connection.timeout);
    }

    connection.controller.abort();

    connection.microphone?.getTracks().forEach(track => track.stop());

    connection.events?.close();

    connection.peer.close();

    connection.delegationController?.abort();

    if (connection.audio) {
        connection.audio.pause();
        connection.audio.srcObject = null;
    }
}

export function useLiveVoice(
    conversationId: number
) {

    const [status, setStatus] =
        useState<LiveVoiceStatus>("idle");

    const [error, setError] =
        useState<string | null>(null);

    const [sessionId, setSessionId] =
        useState<string | null>(null);

    const [notice, setNotice] =
        useState<string | null>(null);

    const connectionRef =
        useRef<LiveConnection | null>(null);

    const audioRef =
        useRef<HTMLAudioElement | null>(null);
    
    const [userTranscript, setUserTranscript] =
        useState("");

    const [assistantTranscript, setAssistantTranscript] =
        useState("");

    const [reasoning, setReasoning] =
        useState(false);

    const [saving, setSaving] =
        useState(false);

    const [pendingArchive, setPendingArchive] =
        useState<LiveArchiveRequest | null>(null);


    function finishConnection(
    connection: LiveConnection,
    closureConfirmed: boolean = false,
    normalClose: boolean = false
) {

    if (
        connectionRef.current !== connection
    ) {
        return;
    }

    connectionRef.current = null;

    connection.delegationController?.abort();

    disposeConnection(connection);

    setStatus("idle");
    setSessionId(null);
    setReasoning(false);

    if (
        connection.sessionId
        && connection.fragments.length > 0
    ) {

        const payload: LiveArchiveRequest = {

            conversation_id:
                connection.conversationId,

            session_id:
                connection.sessionId,

            fragments:
                [...connection.fragments],

            closure_confirmed:
                closureConfirmed,

            learn:
                connection.learn
                && normalClose
        };

        setPendingArchive(payload);

        if (closureConfirmed) {

            void saveArchive(payload);

        } else {

            setNotice(
                "Connection ended without confirmation. "
                + "You can save the partial transcript."
            );
        }
    }
    }

    function collectTranscript(
    connection: LiveConnection,
    event: LiveServerEvent
    ) {

        if (
            typeof event.event_id !== "string"
            || typeof event.delta !== "string"
            || typeof event.start_ms !== "number"
            || typeof event.end_ms !== "number"
        ) {
            return;
        }

        if (
            connection.seenEventIds.has(event.event_id)
        ) {
            return;
        }

        connection.seenEventIds.add(event.event_id);

        const role =
            event.type === "session.input_transcript.delta"
                ? "user"
                : "assistant";

        const fragment: TranscriptFragment = {
            event_id: event.event_id,
            role,
            delta: event.delta,
            start_ms: event.start_ms,
            end_ms: event.end_ms
        };

        connection.fragments.push(fragment);

        if (role === "user") {

            setUserTranscript(
                previous => previous + fragment.delta
            );

        } else {

            setAssistantTranscript(
                previous => previous + fragment.delta
            );
        }

    // Bound the in-memory transcript buffer.
    // End the session before exceeding the archive limit.

        if (
            connection.fragments.length >= 4500
            && !connection.closing
        ) {

            setNotice(
                "Transcript limit reached. End the session to save it."
        );
        }
    }
    
    async function handleDelegation(
    connection: LiveConnection,
    event: LiveServerEvent
    ) {

        const delegation = event.delegation;

        if (
            !delegation
            || delegation.target !== "client"
            || typeof event.offset_ms !== "number"
            || connection.closing
        ) {
         return;
        }

        const offset = event.offset_ms;

        // Supersede any previous reasoning request.

        connection.delegationController?.abort();

        const controller = new AbortController();

        connection.delegationController = controller;

        setReasoning(true);

        function isCurrent() {

            return (
                connectionRef.current === connection
                && connection.delegationController === controller
                && !controller.signal.aborted
                && !connection.closing
            );
        }

        function sendResult(content: string) {

            if (
                !isCurrent()
                || connection.events?.readyState !== "open"
            ) {
                return;
            }

            connection.events.send(
                JSON.stringify({
                    type: "session.commentary.append",
                    event_id: crypto.randomUUID(),
                    delegation_id: delegation!.id,
                    content
                })
            );
        }

        try {

        // Give delayed transcript fragments a short window of opportunity to arrive.

            await new Promise<void>(
                resolve => setTimeout(resolve, 750)
            );

            if (!isCurrent()) return;

            const fragments = connection.fragments
                .filter(
                    fragment =>
                        fragment.start_ms <= offset + 750
            )
            .slice(-400);

            const result = await delegateLiveRequest(
                {
                    conversation_id: connection.conversationId,
                    delegation_id: delegation.id,
                    offset_ms: offset,
                    fragments
                },
                controller.signal
            );

            if (!isCurrent()) return;

            if (result.delegation_id !== delegation.id) {

                throw new Error(
                    "Delegation ID mismatch."
                );
            }   

            sendResult(result.reply);

        } catch (err) {

            if (!isCurrent()) return;

            setError(
                err instanceof Error
                    ? err.message
                    : "Backend reasoning failed."
            );

            try {

                sendResult(
                    "The backend could not complete the request. "
                    + "Please explain that to the user."
                );

            } catch {
            // The data channel may have closed.
            }

        } finally {

            if (
                connectionRef.current === connection
                && connection.delegationController === controller
            ) {

                connection.delegationController = null;

                setReasoning(false);
            }
        }
    }

    async function saveArchive(
    payload: LiveArchiveRequest
) {

    setSaving(true);
    setError(null);

    try {

        const result = await archiveLiveSession(
            payload
        );

        if (!result.saved) {

            throw new Error(
                "Transcript was not saved."
            );
        }

        setPendingArchive(null);

        setNotice(
            `Saved ${result.message_count} conversation messages.`
            + (
                result.learned !== null
                    ? ` Learned or updated ${result.learned} memories.`
                    : ""
            )
        );

    } catch (err) {

        setError(
            err instanceof Error
                ? err.message
                : "Could not save the live transcript."
        );

    } finally {

        setSaving(false);
    }
}


function retryArchive() {

    if (pendingArchive && !saving) {

        void saveArchive(pendingArchive);
    }
}


function discardArchive() {

    if (
        saving
        || !window.confirm(
            "Discard this unsaved live transcript?"
        )
    ) {
        return;
    }

    setPendingArchive(null);

    setNotice(
        "Unsaved transcript discarded."
    );
}
    async function startSession(learn: boolean = false) {

        if (connectionRef.current
            || pendingArchive
            || saving
        ) return;

        setUserTranscript("");
        setAssistantTranscript("");
        setReasoning(false);
        setError(null);
        setNotice(null);
        setStatus("connecting");

        const connection: LiveConnection = {
            peer: new RTCPeerConnection(),
            controller: new AbortController(),
            microphone: null,
            events: null,
            audio: audioRef.current,
            timeout: null,
            conversationId,
            sessionId: null,
            fragments: [],
            seenEventIds: new Set<string>(),
            delegationController: null,
            closing: false,
            learn
        };

        connectionRef.current = connection;

        try {

            // 1. Obtain microphone access.

            const microphone =
                await navigator.mediaDevices.getUserMedia({
                    audio: {
                        echoCancellation: true,
                        noiseSuppression: true,
                        autoGainControl: true
                    },
                    video: false
                });

            if (
                connectionRef.current !== connection
            ) {

                microphone.getTracks().forEach(
                    track => track.stop()
                );

                return;
            }

            connection.microphone = microphone;


            // 2. Add microphone audio to WebRTC.

            for (const track of microphone.getAudioTracks()) {

                connection.peer.addTrack(
                    track,
                    microphone
                );
            }


            // 3. Receive audio from the model.

            connection.peer.ontrack = event => {

                if (
                    connectionRef.current !== connection
                ) {
                    return;
                }

                const audio = connection.audio;

                if (!audio) return;

                audio.srcObject =
                    new MediaStream([event.track]);

                void audio.play().catch(() => {

                    if (
                        connectionRef.current === connection
                    ) {

                        setNotice(
                            "Use the audio player's Play button."
                        );
                    }
                });
            };


            // 4. Establish the JSON event channel.

            const events =
                connection.peer.createDataChannel(
                    "oai-events"
                );

            connection.events = events;

            events.onmessage = message => {

                if (
                    connectionRef.current !== connection
                ) {
                    return;
                }

                let event: LiveServerEvent;

                try {

                    event = JSON.parse(
                        message.data
                    ) as LiveServerEvent;

                } catch {

                    return;
                }
                if (
                    event.type === "session.input_transcript.delta"
                    || event.type === "session.output_transcript.delta"
                ) {

                collectTranscript(connection, event);

                    return;
                }


                if (
                    event.type === "session.delegation.created"
                ) {
                    void handleDelegation(connection, event);

                    return;
                }
                console.debug(
                    "Live event:",
                    event.type
                );

                if (
                    event.type === "session.started"
                ) {

                    if (connection.timeout !== null) {

                        clearTimeout(connection.timeout);

                        connection.timeout = null;
                    }

                    setStatus("connected");

                } else if (
                    event.type === "session.closed"
                ) {

                    setNotice(
                        "Live session ended successfully."
                    );

                    finishConnection(
                        connection,
                        true,
                        event.reason === "close_requested"
                    );

                } else if (
                    event.type === "error"
                ) {

                    setError(
                        "The Live API reported an error."
                    );
                }
            };


            events.onclose = () => {

                if (
                    connectionRef.current !== connection
                ) {
                    return;
                }

                setError(
                    "Live connection closed unexpectedly. " +
                    "Final session usage was not confirmed."
                );

                finishConnection(connection);
            };


            connection.peer.onconnectionstatechange =
                () => {

                    if (
                        connectionRef.current !== connection
                    ) {
                        return;
                    }

                    if (
                        connection.peer.connectionState
                        === "failed"
                    ) {

                        setError(
                            "WebRTC connection failed."
                        );

                        finishConnection(connection);
                    }
                };


            // 5. Generate the browser's SDP offer.

            const offer =
                await connection.peer.createOffer();

            await connection.peer.setLocalDescription(
                offer
            );

            await waitForIceGathering(
                connection.peer
            );

            if (
                connectionRef.current !== connection
            ) {
                return;
            }

            const sdp =
                connection.peer.localDescription?.sdp;

            if (!sdp) {

                throw new Error(
                    "Could not generate SDP offer."
                );
            }


            // 6. Send the offer to FastAPI.

            const result = await createLiveSession(
                sdp,
                connection.controller.signal
            );

            if (
                connectionRef.current !== connection
            ) {
                return;
            }
            
            connection.sessionId = result.session_id;
            setSessionId(result.session_id);


            // 7. Wait for session startup confirmation.

            connection.timeout = setTimeout(() => {

                if (
                    connectionRef.current !== connection
                ) {
                    return;
                }

                setError(
                    "Live session startup timed out."
                );

                finishConnection(connection);

            }, 20000);


            // 8. Apply OpenAI's SDP answer.

            await connection.peer.setRemoteDescription({
                type: "answer",
                sdp: result.sdp
            });


        } catch (err) {

            if (
                connectionRef.current !== connection
            ) {
                return;
            }

            setError(
                err instanceof Error
                    ? err.message
                    : "Could not establish live session."
            );

            finishConnection(connection);
        }
    }


    function endSession() {

        const connection =
            connectionRef.current;

        if (!connection) return;

        if (status === "closing") return;

        if (
            status !== "connected"
            || connection.events?.readyState !== "open"
        ) {

            setNotice(
                "Connection attempt cancelled. " +
                "Server session closure is unconfirmed."
            );

            finishConnection(connection);

            return;
        }

        setStatus("closing");

        connection.closing = true;
        connection.delegationController?.abort();
        setReasoning(false);

        // Mute microphone while finalizing.
        connection.microphone?.getAudioTracks().forEach(
            track => {
                track.enabled = false;
            }
        );

        try {

            connection.events.send(
                JSON.stringify({
                    type: "session.close"
                })
            );

        } catch {

            setError(
                "Could not confirm session closure."
            );

            finishConnection(connection);

            return;
        }

        connection.timeout = setTimeout(() => {

            if (
                connectionRef.current !== connection
            ) {
                return;
            }

            setError(
                "Session closure timed out. " +
                "Final usage was not confirmed."
            );

            finishConnection(connection);

        }, 15000);
    }


    useEffect(() => {

        return () => {

            const connection =
                connectionRef.current;

            connectionRef.current = null;

            if (connection) {
                disposeConnection(connection);
            }
        };

    }, []);


    return {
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
    };
}