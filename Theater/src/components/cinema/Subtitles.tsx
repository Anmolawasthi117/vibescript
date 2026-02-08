/**
 * Subtitles component - Karaoke-style text with word-level highlighting
 */

import { useRef } from 'react';
import { motion } from 'framer-motion';

interface SubtitlesProps {
  text: string;
  timestamps: Record<string, number>;
  isVisible?: boolean;
}

export function Subtitles({ text, timestamps, isVisible = true }: SubtitlesProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  // Split text into words and assign IDs
  const words = text.split(/\s+/).filter(Boolean);

  // Generate word IDs that match timestamp keys (word_0, word_1, etc.)
  const wordElements = words.map((word, index) => {
    const wordId = `word_${index}`;
    const hasTimestamp = timestamps[wordId] !== undefined;

    return (
      <span
        key={wordId}
        data-word-id={wordId}
        className={`
          inline-block mx-1 transition-colors duration-200
          ${hasTimestamp ? 'cursor-pointer hover:text-amber-400/70' : ''}
        `}
      >
        {word}
      </span>
    );
  });

  return (
    <motion.div
      ref={containerRef}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: isVisible ? 1 : 0, y: isVisible ? 0 : 20 }}
      transition={{ duration: 0.5, ease: 'easeOut' }}
      className="w-full max-w-4xl mx-auto px-6 py-8"
    >
      <div className="text-center">
        <p className="text-xl md:text-2xl leading-relaxed text-white font-light">
          {wordElements}
        </p>
      </div>
    </motion.div>
  );
}

