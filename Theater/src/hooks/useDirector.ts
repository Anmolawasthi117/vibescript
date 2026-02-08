/**
 * TanStack Query hooks for Director API integration
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../lib/api';
import type { CastSwitchRequest } from '../types/api';

/**
 * Upload PDF mutation
 */
export function useIngestPDF() {
    return useMutation({
        mutationFn: ({ file, titleOverride, forceCharacter }: {
            file: File;
            titleOverride?: string;
            forceCharacter?: string;
        }) => api.uploadPDF(file, titleOverride, forceCharacter),
    });
}

/**
 * Get page content query
 */
export function usePageContent(bookId: string | null, pageNum: number, enabled = true) {
    return useQuery({
        queryKey: ['page', bookId, pageNum],
        queryFn: () => {
            if (!bookId) throw new Error('No book ID');
            return api.getPage(bookId, pageNum);
        },
        enabled: enabled && !!bookId,
        staleTime: Infinity, // Pages don't change once generated
        gcTime: 1000 * 60 * 30, // Keep in cache for 30 minutes
    });
}

/**
 * Get all characters query
 */
export function useCharacters() {
    return useQuery({
        queryKey: ['characters'],
        queryFn: () => api.getCharacters(),
        staleTime: Infinity, // Characters list is static
    });
}

/**
 * Get single character query
 */
export function useCharacter(characterId: string | null) {
    return useQuery({
        queryKey: ['character', characterId],
        queryFn: () => {
            if (!characterId) throw new Error('No character ID');
            return api.getCharacter(characterId);
        },
        enabled: !!characterId,
        staleTime: Infinity,
    });
}

/**
 * Switch cast mutation
 */
export function useSwitchCast() {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: (request: CastSwitchRequest) => api.switchCast(request),
        onSuccess: (data) => {
            // Invalidate page queries to force regeneration with new voice
            queryClient.invalidateQueries({ queryKey: ['page', data.book_id] });
        },
    });
}

/**
 * Health check query
 */
export function useHealth() {
    return useQuery({
        queryKey: ['health'],
        queryFn: () => api.health(),
        refetchInterval: 30000, // Poll every 30 seconds
    });
}

