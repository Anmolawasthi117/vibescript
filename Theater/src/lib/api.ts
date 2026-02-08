/**
 * API client for Director backend communication
 */

import type {
    IngestResponse,
    PageResponse,
    CharacterListResponse,
    CharacterProfile,
    CastSwitchRequest,
    CastSwitchResponse,
    HealthResponse,
} from '../types/api';
import { API_BASE_URL } from './constants';

class DirectorAPI {
    private baseURL: string;

    constructor(baseURL: string = API_BASE_URL) {
        this.baseURL = baseURL;
    }

    /**
     * Upload and analyze a PDF
     */
    async uploadPDF(file: File, titleOverride?: string, forceCharacter?: string): Promise<IngestResponse> {
        const formData = new FormData();
        formData.append('file', file);
        if (titleOverride) formData.append('title_override', titleOverride);
        if (forceCharacter) formData.append('force_character', forceCharacter);

        const response = await fetch(`${this.baseURL}/v1/ingest`, {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Upload failed');
        }

        return response.json();
    }

    /**
     * Get page content (text, narration, image, audio, timestamps)
     */
    async getPage(
        bookId: string,
        pageNum: number,
        options?: { regenerate?: boolean; skipImage?: boolean; skipAudio?: boolean }
    ): Promise<PageResponse> {
        const params = new URLSearchParams();
        if (options?.regenerate) params.append('regenerate', 'true');
        if (options?.skipImage) params.append('skip_image', 'true');
        if (options?.skipAudio) params.append('skip_audio', 'true');

        const url = `${this.baseURL}/v1/page/${bookId}/${pageNum}${params.toString() ? '?' + params.toString() : ''}`;
        const response = await fetch(url);

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to get page');
        }

        return response.json();
    }

    /**
     * Get audio file URL for a page
     */
    getAudioURL(bookId: string, pageNum: number): string {
        return `${this.baseURL}/v1/audio/${bookId}/${pageNum}`;
    }

    /**
     * Get image file URL for a page
     */
    getImageURL(bookId: string, pageNum: number): string {
        return `${this.baseURL}/v1/image/${bookId}/${pageNum}`;
    }

    /**
     * Get BGM audio URL for a mood
     */
    getBGMURL(mood: string): string {
        return `${this.baseURL}/v1/bgm/${mood}`;
    }

    /**
     * Get all available narrator characters
     */
    async getCharacters(): Promise<CharacterListResponse> {
        const response = await fetch(`${this.baseURL}/v1/characters`);

        if (!response.ok) {
            throw new Error('Failed to fetch characters');
        }

        return response.json();
    }

    /**
     * Get a specific character by ID
     */
    async getCharacter(characterId: string): Promise<CharacterProfile> {
        const response = await fetch(`${this.baseURL}/v1/characters/${characterId}`);

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Character not found');
        }

        return response.json();
    }

    /**
     * Switch narrator character for a book
     */
    async switchCast(request: CastSwitchRequest): Promise<CastSwitchResponse> {
        const response = await fetch(`${this.baseURL}/v1/cast-switch`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(request),
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Cast switch failed');
        }

        return response.json();
    }

    /**
     * Health check
     */
    async health(): Promise<HealthResponse> {
        const response = await fetch(`${this.baseURL}/health`);

        if (!response.ok) {
            throw new Error('Health check failed');
        }

        return response.json();
    }
}

export const api = new DirectorAPI();

