import {
    useEffect,
    useRef,
    useState
} from "react";

import {
    createLiveSession
} from "../services/api";

import type {
    LiveVoiceStatus,
    LiveServerEvent
} from "../types/live";


interface LiveConnection {

    peer: RTCPeerConnection;

    controller: AbortController;

    microphone: MediaStream | null;

    events: RTCDataChannel | null;

    audio: HTMLAudioElement | null;

    timeout: ReturnType<typeof setTimeout> | null;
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

    if (connection.audio) {
        connection.audio.pause();
        connection.audio.srcObject = null;
    }
}

export function useLiveVoice() {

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


    function finishConnection(
        connection: LiveConnection
    ) {

        if (
            connectionRef.current !== connection
        ) {
            return;
        }

        connectionRef.current = null;

        disposeConnection(connection);

        setStatus("idle");
        setSessionId(null);
    }


    async function startSession() {

        if (connectionRef.current) return;

        setError(null);
        setNotice(null);
        setStatus("connecting");

        const connection: LiveConnection = {
            peer: new RTCPeerConnection(),
            controller: new AbortController(),
            microphone: null,
            events: null,
            audio: audioRef.current,
            timeout: null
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

                    finishConnection(connection);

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
        startSession,
        endSession
    };
}