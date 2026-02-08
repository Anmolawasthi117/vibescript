/**
 * Zustand store for global application state
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface StoryState {
    // Current session
    bookId: string | null;
    bookTitle: string | null;
    currentPage: number;
    totalPages: number;
    startPage: number;

    // Playback state
    isPlaying: boolean;
    currentTime: number;
    duration: number;
    volume: number;

    // Character
    characterId: string;
    characterName: string;

    // UI state
    isLoading: boolean;
    error: string | null;
    showControls: boolean;

    // Actions
    setBook: (bookId: string, title: string, totalPages: number, startPage: number, characterId: string, characterName: string) => void;
    setPage: (page: number) => void;
    nextPage: () => void;
    previousPage: () => void;
    setPlaying: (playing: boolean) => void;
    togglePlay: () => void;
    setCurrentTime: (time: number) => void;
    setDuration: (duration: number) => void;
    setVolume: (volume: number) => void;
    setCharacter: (id: string, name: string) => void;
    setLoading: (loading: boolean) => void;
    setError: (error: string | null) => void;
    setShowControls: (show: boolean) => void;
    reset: () => void;
}

const initialState = {
    bookId: null,
    bookTitle: null,
    currentPage: 1,
    totalPages: 0,
    startPage: 1,
    isPlaying: false,
    currentTime: 0,
    duration: 0,
    volume: 0.8,
    characterId: 'vikram',
    characterName: 'Vikram the Detective',
    isLoading: false,
    error: null,
    showControls: true,
};

export const useStoryStore = create<StoryState>()(
    persist(
        (set, get) => ({
            ...initialState,

            setBook: (bookId, title, totalPages, startPage, characterId, characterName) =>
                set({
                    bookId,
                    bookTitle: title,
                    totalPages,
                    startPage,
                    currentPage: startPage,
                    characterId,
                    characterName,
                    error: null,
                }),

            setPage: (page) => {
                const { totalPages } = get();
                if (page >= 1 && page <= totalPages) {
                    set({ currentPage: page, isPlaying: false, currentTime: 0 });
                }
            },

            nextPage: () => {
                const { currentPage, totalPages } = get();
                if (currentPage < totalPages) {
                    set({ currentPage: currentPage + 1, isPlaying: false, currentTime: 0 });
                }
            },

            previousPage: () => {
                const { currentPage } = get();
                if (currentPage > 1) {
                    set({ currentPage: currentPage - 1, isPlaying: false, currentTime: 0 });
                }
            },

            setPlaying: (playing) => set({ isPlaying: playing }),

            togglePlay: () => set((state) => ({ isPlaying: !state.isPlaying })),

            setCurrentTime: (time) => set({ currentTime: time }),

            setDuration: (duration) => set({ duration }),

            setVolume: (volume) => set({ volume: Math.max(0, Math.min(1, volume)) }),

            setCharacter: (id, name) => set({ characterId: id, characterName: name }),

            setLoading: (loading) => set({ isLoading: loading }),

            setError: (error) => set({ error }),

            setShowControls: (show) => set({ showControls: show }),

            reset: () => set(initialState),
        }),
        {
            name: 'vibescript-theater',
            partialize: (state) => ({
                bookId: state.bookId,
                bookTitle: state.bookTitle,
                currentPage: state.currentPage,
                totalPages: state.totalPages,
                startPage: state.startPage,
                characterId: state.characterId,
                characterName: state.characterName,
                volume: state.volume,
            }),
        }
    )
);

