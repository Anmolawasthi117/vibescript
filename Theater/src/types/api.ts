/**
 * TypeScript type definitions for Director API responses
 * Matches the Pydantic schemas from the backend
 */

export interface VibeReport {
    primary_genre: string;
    secondary_genre?: string | null;
    mood: string;
    themes: string[];
    language_ratio: Record<string, number>;
    complexity: string;
}

export interface SuggestedCast {
    character_id: string;
    name: string;
    voice_engine: 'kokoro-tts' | 'edge-tts';
    confidence: number;
    reason: string;
}

export interface IngestResponse {
    book_id: string;
    title: string;
    total_pages: number;
    start_page: number;
    vibe_report: VibeReport;
    suggested_cast: SuggestedCast;
    processing_time_ms: number;
}

export interface PageResponse {
    book_id: string;
    page_num: number;
    text: string;
    narration: string;
    image_url: string | null;
    audio_url: string | null;
    bgm_mood: string;
    timestamps: Record<string, number>;
    is_cached: boolean;
    generation_time_ms?: number | null;
    status: 'completed' | 'partial' | 'failed';
}

export interface CharacterProfile {
    id: string;
    name: string;
    description: string;
    genre_affinity: string[];
    language: string;
    sample_audio_url?: string | null;
}

export interface CharacterListResponse {
    characters: CharacterProfile[];
    total: number;
}

export interface CastSwitchRequest {
    book_id: string;
    character_id: string;
    recalculate_buffer: boolean;
}

export interface CastSwitchResponse {
    success: boolean;
    book_id: string;
    new_character: SuggestedCast;
    pages_to_regenerate: number;
    message: string;
}

export interface ModelStatus {
    name: string;
    loaded: boolean;
    device: string;
    memory_mb?: number | null;
}

export interface HealthResponse {
    status: string;
    version: string;
    models: ModelStatus[];
    gpu_available: boolean;
    gpu_memory_free_mb?: number | null;
}

export interface ErrorResponse {
    error: string;
    detail?: string | null;
    code: string;
}

