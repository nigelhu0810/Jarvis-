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

    event_id?: string;

    delta?: string;

    start_ms?: number;

    end_ms?: number;

    offset_ms?: number;

    reason?: string;

    delegation?: {
        id: string;
        target: string;
    };
}

export interface TranscriptFragment {
    event_id: string;
    role: "user" | "assistant";
    delta: string;
    start_ms: number;
    end_ms: number;
}

export interface LiveDelegationRequest {
    conversation_id: number;
    delegation_id: string;
    offset_ms: number;
    fragments: TranscriptFragment[];
}

export interface LiveDelegationResponse {
    delegation_id: string;
    reply: string;
}

export interface LiveArchiveRequest {
    conversation_id: number;
    session_id: string;
    fragments: TranscriptFragment[];
    closure_confirmed: boolean;
    learn: boolean;
}

export interface LiveArchiveResponse {
    saved: boolean;
    already_saved: boolean;
    message_count: number;
    learned: number | null;
}