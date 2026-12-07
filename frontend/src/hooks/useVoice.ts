import { useEffect, useRef, useState } from "react";
import { transcribeAudio } from "../services/api";


type VoiceStatus =
    | "idle"
    | "requesting"
    | "recording"
    | "transcribing"
    | "generating"
    | "speaking";


type SubmitMessage = (
    message: string,
    onReply?: (reply: string) => void
) => Promise<boolean>;


export function useVoice(
    submitMessage: SubmitMessage
) {

    const [status, setStatus] =
        useState<VoiceStatus>("idle");

    const [error, setError] =
        useState<string | null>(null);

    const recorderRef =
        useRef<MediaRecorder | null>(null);

    const streamRef =
        useRef<MediaStream | null>(null);

    const utteranceRef =
        useRef<SpeechSynthesisUtterance | null>(null);


    function releaseMicrophone() {
        streamRef.current?.getTracks().forEach(
            (track) => track.stop()
        );

        streamRef.current = null;
    }


    function speakReply(text: string) {

        if (!("speechSynthesis" in window)) {
            setError("Speech synthesis is unavailable.");
            setStatus("idle");
            return;
        }

        window.speechSynthesis.cancel();

        const utterance =
            new SpeechSynthesisUtterance(text);

        utterance.lang = "en-GB";
        utterance.rate = 1.0;
        utterance.pitch = 0.9;

        const voices =
            window.speechSynthesis.getVoices();

        const preferredVoice = voices.find(
            (voice) =>
                voice.lang === "en-GB" &&
                voice.localService
        );

        if (preferredVoice) {
            utterance.voice = preferredVoice;
        }

        utteranceRef.current = utterance;

        setStatus("speaking");

        utterance.onend = () => {
            if (utteranceRef.current !== utterance) {
                return;
            }

            utteranceRef.current = null;
            setStatus("idle");
        };

        utterance.onerror = () => {
            if (utteranceRef.current !== utterance) {
                return;
            }

            utteranceRef.current = null;
            setError("Could not play the spoken response.");
            setStatus("idle");
        };

        window.speechSynthesis.speak(utterance);
    }


    function stopSpeaking() {
        utteranceRef.current = null;

        if ("speechSynthesis" in window) {
            window.speechSynthesis.cancel();
        }

        setStatus("idle");
    }


    async function startRecording() {

        if (status !== "idle") return;

        setError(null);
        setStatus("requesting");

        try {

            const stream =
                await navigator.mediaDevices.getUserMedia({
                    audio: true,
                    video: false,
                });

            streamRef.current = stream;

            const recorder = new MediaRecorder(stream);

            recorderRef.current = recorder;

            const chunks: Blob[] = [];

            let recordingFailed = false;

            recorder.ondataavailable = (event) => {

                if (event.data.size > 0) {
                    chunks.push(event.data);
                }
            };

            recorder.onerror = () => {
                recordingFailed = true;
                releaseMicrophone();
                recorderRef.current = null;

                setError("Microphone recording failed.");
                setStatus("idle");
            };

            recorder.onstop = async () => {

                releaseMicrophone();
                recorderRef.current = null;

                if (recordingFailed) return;

                setStatus("transcribing");

                try {

                    const audio = new Blob(
                        chunks,
                        {
                            type:
                                recorder.mimeType ||
                                chunks[0]?.type
                        }
                    );

                    if (audio.size === 0) {
                        throw new Error(
                            "No audio was recorded."
                        );
                    }

                    const result =
                        await transcribeAudio(audio);

                    const transcript =
                        result.transcript.trim();

                    if (!transcript) {
                        throw new Error(
                            "No speech was recognized."
                        );
                    }

                    setStatus("generating");

                    let reply = "";

                    const success = await submitMessage(
                        transcript,
                        (text) => {
                            reply = text;
                        }
                    );

                    if (success && reply) {
                        speakReply(reply);
                        return;
                    }

                } catch (err) {

                    setError(
                        err instanceof Error
                            ? err.message
                            : "Voice interaction failed."
                    );
                }

                setStatus("idle");
            };

            recorder.start();

            setStatus("recording");

        } catch (err) {

            releaseMicrophone();
            recorderRef.current = null;

            setError(
                err instanceof Error
                    ? err.message
                    : "Could not access microphone."
            );

            setStatus("idle");
        }
    }


    function stopRecording() {

        const recorder = recorderRef.current;

        if (recorder?.state === "recording") {
            setStatus("transcribing");
            recorder.stop();
        }
    }


    useEffect(() => {

        return () => {

            const recorder = recorderRef.current;

            if (recorder) {
                recorder.onstop = null;
                recorder.ondataavailable = null;
                recorder.onerror = null;

                if (recorder.state !== "inactive") {
                    recorder.stop();
                }
            }

            streamRef.current?.getTracks().forEach(
                (track) => track.stop()
            );

            utteranceRef.current = null;

            if ("speechSynthesis" in window) {
                window.speechSynthesis.cancel();
            }
        };

    }, []);


    return {
        status,
        error,
        startRecording,
        stopRecording,
        speakReply,
        stopSpeaking,
    };
}