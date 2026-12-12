export interface PersonalMemory {
    id: number;
    key: string;
    category: string;
    content: string;
    created_at: string;
    updated_at: string;
}

export interface MemoryUpdate {
    content: string;
    expected_updated_at: string;
}

export interface MemoryDeleteResponse {
    deleted: boolean;
}