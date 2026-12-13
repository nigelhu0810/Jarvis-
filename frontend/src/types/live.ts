export interface LiveSessionResponse {
    session_id: string;
    sdp: string;
}

export type LiveVoiceStatus =
    | "idle"
    | "connecting"
    | "connected"
    | "closing";


export interface LiveServerEvent {
    type: string;
}