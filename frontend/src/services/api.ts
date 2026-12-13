import type {
    ChatRequest,
    ChatResponse,
    ConversationSummary,
    ConversationDetail,
    StreamEvent,
    ConversationRename,
    ConversationDeleteResponse
} from '../types/chat';

import type {
    PersonalMemory,
    MemoryUpdate,
    MemoryDeleteResponse
} from '../types/memory';

import type {
    LiveSessionResponse,
    LiveDelegationRequest,
    LiveDelegationResponse,
    LiveArchiveRequest,
    LiveArchiveResponse
} from '../types/live';


export interface HealthResponse{
    service: string;
    status: string;
    version: string;
    database: string;
}

async function apiRequest<T>(
    path: string,
    options?: RequestInit
): Promise<T> {
    const response = await fetch(`/api/v1${path}`, options)

    if (!response.ok) {
        const data = await response.json().catch(() => null);

        const detail =
            typeof data?.detail === "string"
                ? data.detail
                : `HTTP error: ${response.status}`;

        throw new Error(detail);
        
    }
    return response.json();
}


export async function getHealth(): Promise<HealthResponse> {
    return apiRequest<HealthResponse>('/health');
}

export function getConversations(): Promise<ConversationSummary[]> {
    return apiRequest<ConversationSummary[]>('/conversations');
}

export function getConversation(id: number): Promise<ConversationDetail> {
    return apiRequest<ConversationDetail>(`/conversations/${id}`);
}

export function createConversation(title: string): Promise<ConversationSummary> {
    return apiRequest<ConversationSummary>('/conversations', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ title })
    });
}

export function sendMessage(request: ChatRequest): Promise<ChatResponse> {
    return apiRequest<ChatResponse>('/chat', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(request)
    });
}

export async function streamMessage(
    request: ChatRequest,
    onDelta: (text: string) => void,
    signal?: AbortSignal
): Promise<void> {

    const response = await fetch("/api/v1/chat/stream", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        },
        body: JSON.stringify(request),
        signal,
    });

    if (!response.ok) {
        const data = await response.json().catch(() => null);

        const detail =
            typeof data?.detail === "string"
                ? data.detail
                : `HTTP error: ${response.status}`;

        throw new Error(detail);
    }

    if (!response.body) {
        throw new Error("Response stream is unavailable.");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    let buffer = "";

    try {
        while (true) {

            const { value, done } = await reader.read();

            if (done) {
                break;
            }

            buffer += decoder.decode(value, {
                stream: true,
            });

            let boundary: number;

            while ((boundary = buffer.indexOf("\n\n")) !== -1) {

                const frame = buffer.slice(0, boundary);

                buffer = buffer.slice(boundary + 2);

                if (!frame.startsWith("data: ")) {
                    continue;
                }

                const event = JSON.parse(
                    frame.slice(6)
                ) as StreamEvent;

                if (event.type === "delta") {

                    onDelta(event.text);

                } else if (event.type === "done") {

                    return;

                } else if (event.type === "error") {

                    throw new Error(event.detail);
                }
            }
        }

        throw new Error(
            "Stream ended before completion."
        );

    } finally {
        await reader.cancel().catch(() => undefined);
        reader.releaseLock();
    }
}

export interface TranscriptionResponse {
    transcript: string;
}

export function transcribeAudio(
    audio: Blob
): Promise<TranscriptionResponse> {
    
    const formData = new FormData();

    const mimeType = audio.type.toLowerCase();

    let extension: string;

    if(mimeType.includes("mp4")) {
        extension = "mp4";
    } else if (mimeType.includes("webm")) {
        extension = "webm";
    } else if (mimeType.includes("ogg")) {
        extension = "ogg";
    } else if (mimeType.includes("wav")) {
        extension = "wav";
    } else {
        throw new Error("Unsupported audio format");
    }

    formData.append("file", audio, `recording.${extension}`);

    return apiRequest<TranscriptionResponse>('/voice/transcribe', {
        method: 'POST',
        body: formData
    });
}

export function getMemories(): Promise<PersonalMemory[]> {
    return apiRequest<PersonalMemory[]>('/memories'
    );
}

export function updateMemory(
    id: number,
    payload: MemoryUpdate
): Promise<PersonalMemory> {
    return apiRequest<PersonalMemory>(`/memories/${id}`, {
        method: 'PATCH',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload),
    });
}

export function deleteMemory(
    id: number
): Promise<MemoryDeleteResponse> {
    return apiRequest<MemoryDeleteResponse>(`/memories/${id}`, {
        method: 'DELETE'
    });
}

export function renameConversation(
    id: number,
    payload: ConversationRename
): Promise<ConversationSummary> {

    return apiRequest<ConversationSummary>(
        `/conversations/${id}`,
        {
            method: "PATCH",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        }
    );
}


export function deleteConversation(
    id: number
): Promise<ConversationDeleteResponse> {

    return apiRequest<ConversationDeleteResponse>(
        `/conversations/${id}`,
        {
            method: "DELETE"
        }
    );
}

export function createLiveSession(
    sdp: string,
    signal?: AbortSignal
): Promise<LiveSessionResponse> {

    return apiRequest<LiveSessionResponse>(
        "/voice/live/session",
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ sdp }),
            signal
        }
    );
}

export function delegateLiveRequest(
    payload: LiveDelegationRequest,
    signal?: AbortSignal
): Promise<LiveDelegationResponse> {

    return apiRequest<LiveDelegationResponse>(
        "/voice/live/delegate",
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload),
            signal
        }
    );
}


export function archiveLiveSession(
    payload: LiveArchiveRequest
): Promise<LiveArchiveResponse> {

    return apiRequest<LiveArchiveResponse>(
        "/voice/live/archive",
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(payload)
        }
    );
}