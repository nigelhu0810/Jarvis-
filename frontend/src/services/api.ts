export interface HealthResponse{
    service: string;
    status: string;
    version: string;
    database: string;
}

export async function getHealth(): Promise<HealthResponse> {
    const response = await fetch('/api/v1/health');

    if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
    }

    return response.json();
}