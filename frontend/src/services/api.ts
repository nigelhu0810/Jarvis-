import type {
    ChatRequest,
    ChatResponse,
    ConversationSummary,
    ConversationDetail
} from '../types/chat';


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