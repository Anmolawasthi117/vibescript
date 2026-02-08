/**
 * Prefetch hook for predictive page loading
 */

import { useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';
import { api } from '../lib/api';
import { PREFETCH_COUNT } from '../lib/constants';

interface UsePrefetchOptions {
    bookId: string | null;
    currentPage: number;
    totalPages: number;
    enabled?: boolean;
}

/**
 * Prefetch upcoming pages for instant navigation
 */
export function usePrefetch({ bookId, currentPage, totalPages, enabled = true }: UsePrefetchOptions) {
    const queryClient = useQueryClient();

    useEffect(() => {
        if (!enabled || !bookId) return;

        // Prefetch next N pages
        for (let i = 1; i <= PREFETCH_COUNT; i++) {
            const nextPage = currentPage + i;
            if (nextPage <= totalPages) {
                // Prefetch page data
                queryClient.prefetchQuery({
                    queryKey: ['page', bookId, nextPage],
                    queryFn: () => api.getPage(bookId, nextPage),
                    staleTime: Infinity,
                });

                // Preload image
                queryClient.prefetchQuery({
                    queryKey: ['page', bookId, nextPage],
                    queryFn: async () => {
                        const pageData = await api.getPage(bookId, nextPage);
                        if (pageData.image_url) {
                            const img = new Image();
                            img.src = api.getImageURL(bookId, nextPage);
                        }
                        return pageData;
                    },
                });

                // Preload audio
                if (typeof Audio !== 'undefined') {
                    const audio = new Audio();
                    audio.preload = 'auto';
                    audio.src = api.getAudioURL(bookId, nextPage);
                }
            }
        }
    }, [bookId, currentPage, totalPages, enabled, queryClient]);
}

