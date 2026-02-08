/**
 * Audio sync hook for word-level karaoke highlighting
 */

import { useEffect, useRef, useCallback } from 'react';
import type { RefObject } from 'react';
import gsap from 'gsap';
import { ANIMATION_DURATIONS, COLORS } from '../lib/constants';

interface UseAudioSyncOptions {
    audioRef: RefObject<HTMLAudioElement | null>;
    timestamps: Record<string, number>;
    isPlaying: boolean;
    onTimeUpdate?: (time: number) => void;
}

/**
 * Synchronize word highlighting with audio playback
 */
export function useAudioSync({ audioRef, timestamps, isPlaying, onTimeUpdate }: UseAudioSyncOptions) {
    const currentWordIdRef = useRef<string | null>(null);
    const timestampEntriesRef = useRef<Array<[string, number]>>([]);

    // Convert timestamps object to sorted array for efficient lookup
    useEffect(() => {
        timestampEntriesRef.current = Object.entries(timestamps).sort((a, b) => a[1] - b[1]);
    }, [timestamps]);

    // Handle time update from audio element
    const handleTimeUpdate = useCallback(() => {
        const audio = audioRef.current;
        if (!audio) return;

        const currentTime = audio.currentTime * 1000; // Convert to milliseconds
        onTimeUpdate?.(currentTime);

        if (timestampEntriesRef.current.length === 0) return;

        // Find the active word based on current time
        let activeWordId: string | null = null;
        for (let i = 0; i < timestampEntriesRef.current.length; i++) {
            const [wordId, startTime] = timestampEntriesRef.current[i];
            const nextEntry = timestampEntriesRef.current[i + 1];
            const endTime = nextEntry ? nextEntry[1] : audio.duration * 1000;

            if (currentTime >= startTime && currentTime < endTime) {
                activeWordId = wordId;
                break;
            }
        }

        // Update highlighting if word changed
        if (activeWordId && activeWordId !== currentWordIdRef.current) {
            // Remove highlight from previous word
            if (currentWordIdRef.current) {
                const prevElement = document.querySelector(`[data-word-id="${currentWordIdRef.current}"]`);
                if (prevElement) {
                    gsap.to(prevElement, {
                        color: COLORS.textPrimary,
                        duration: ANIMATION_DURATIONS.normal,
                        ease: 'power2.out',
                    });
                }
            }

            // Add highlight to current word
            const currentElement = document.querySelector(`[data-word-id="${activeWordId}"]`);
            if (currentElement) {
                gsap.to(currentElement, {
                    color: COLORS.accentGold,
                    duration: ANIMATION_DURATIONS.wordGlow,
                    ease: 'power2.inOut',
                });

                // Scroll word into view if needed
                currentElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'center',
                    inline: 'nearest',
                });
            }

            currentWordIdRef.current = activeWordId;
        }
    }, [audioRef, onTimeUpdate]);

    // Attach event listeners
    useEffect(() => {
        const audio = audioRef.current;
        if (!audio) return;

        audio.addEventListener('timeupdate', handleTimeUpdate);

        return () => {
            audio.removeEventListener('timeupdate', handleTimeUpdate);
        };
    }, [audioRef, handleTimeUpdate]);

    // Reset highlighting when playback stops
    useEffect(() => {
        if (!isPlaying && currentWordIdRef.current) {
            const element = document.querySelector(`[data-word-id="${currentWordIdRef.current}"]`);
            if (element) {
                gsap.to(element, {
                    color: COLORS.textPrimary,
                    duration: ANIMATION_DURATIONS.normal,
                    ease: 'power2.out',
                });
            }
            currentWordIdRef.current = null;
        }
    }, [isPlaying]);

    return {
        currentWordId: currentWordIdRef.current,
    };
}






