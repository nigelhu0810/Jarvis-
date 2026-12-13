export interface Message {
    id: number
    role: "user" | "assistant"
    content: string;
    created_at: string;
}

export interface ConversationSummary {
    id: number;
    title: string;
    created_at: string;
}

export interface ConversationDetail extends ConversationSummary {
    messages: Message[];
}

export interface ChatRequest {
    conversation_id: number;
    message: string;
}

export interface ChatResponse {
    conversation_id: number;
    reply: string;
    model: string;
}

export type StreamEvent = 
    | { type: "delta"; text: string }
    | { type: "done"; conversation_id: number }
    | { type: "error"; detail: string }


export interface PendingExchange {
    user: string;
    reply: string;
}

export interface ConversationRename {
    title: string;
}

export interface ConversationDeleteResponse {
    deleted: boolean;
}