/**
 * Application constants and configuration
 */

export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const PREFETCH_COUNT = 3; // Number of pages to prefetch ahead

export const COLORS = {
    bgDark: '#0a0a0a',
    bgCard: 'rgba(30, 30, 30, 0.7)',
    accentGold: '#fbbf24',
    textPrimary: '#ffffff',
    textSecondary: '#a3a3a3',
} as const;

export const ANIMATION_DURATIONS = {
    fast: 0.2,
    normal: 0.3,
    slow: 0.5,
    wordGlow: 0.1,
} as const;

export const GENRE_ICONS: Record<string, string> = {
    mystery: '🔍',
    romance: '💕',
    action: '⚔️',
    'non-fiction': '📚',
    drama: '🎭',
    comedy: '😂',
    horror: '👻',
    fantasy: '🐉',
    'sci-fi': '🚀',
};

export const MOOD_COLORS: Record<string, string> = {
    peaceful: '#60a5fa',
    tense: '#dc2626',
    romantic: '#ec4899',
    mysterious: '#8b5cf6',
    energetic: '#f59e0b',
    melancholic: '#6b7280',
};

