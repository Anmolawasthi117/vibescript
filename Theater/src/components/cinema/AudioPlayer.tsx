/**
 * AudioPlayer component - Custom audio player with sync capabilities
 */


import { useRef, useEffect, useState } from 'react';
import type { ChangeEvent } from 'react';
import { Play, Pause, Volume2, VolumeX } from 'lucide-react';
import { useStoryStore } from '../../store/useStore';
import { useAudioSync } from '../../hooks/useAudioSync';
import { motion } from 'framer-motion';

interface AudioPlayerProps {
  audioUrl: string | null;
  timestamps: Record<string, number>;
  onEnded?: () => void;
}

export function AudioPlayer({ audioUrl, timestamps, onEnded }: AudioPlayerProps) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const {
    isPlaying,
    setPlaying,
    volume,
    setVolume,
    setDuration,
    setCurrentTime,
  } = useStoryStore();

  const [isMuted, setIsMuted] = useState(false);

  // Use audio sync hook
  useAudioSync({
    audioRef,
    timestamps,
    isPlaying,
    onTimeUpdate: setCurrentTime,
  });

  // Handle play/pause
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    if (isPlaying) {
      audio.play().catch((err) => {
        console.error('Playback failed:', err);
        setPlaying(false);
      });
    } else {
      audio.pause();
    }
  }, [isPlaying, setPlaying]);

  // Handle volume changes
  useEffect(() => {
    const audio = audioRef.current;
    if (audio) {
      audio.volume = isMuted ? 0 : volume;
    }
  }, [volume, isMuted]);

  // Handle audio loaded
  const handleLoadedMetadata = () => {
    const audio = audioRef.current;
    if (audio) {
      setDuration(audio.duration * 1000); // Convert to milliseconds
    }
  };

  // Handle audio ended
  const handleEnded = () => {
    setPlaying(false);
    onEnded?.();
  };

  const toggleMute = () => {
    setIsMuted(!isMuted);
  };

  const handleVolumeChange = (e: ChangeEvent<HTMLInputElement>) => {
    const newVolume = parseFloat(e.target.value);
    setVolume(newVolume);
    if (newVolume > 0) setIsMuted(false);
  };

  if (!audioUrl) {
    return (
      <div className="flex items-center gap-3 text-gray-500">
        <div className="w-10 h-10 rounded-full bg-gray-800 flex items-center justify-center">
          <Play className="w-5 h-5" />
        </div>
        <span className="text-sm">Audio generating...</span>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-4">
      {/* Hidden audio element */}
      <audio
        ref={audioRef}
        src={audioUrl}
        onLoadedMetadata={handleLoadedMetadata}
        onEnded={handleEnded}
        preload="auto"
      />

      {/* Play/Pause button */}
      <motion.button
        whileHover={{ scale: 1.1 }}
        whileTap={{ scale: 0.9 }}
        onClick={() => setPlaying(!isPlaying)}
        className="w-12 h-12 rounded-full bg-amber-500 hover:bg-amber-600 flex items-center justify-center transition-colors"
      >
        {isPlaying ? (
          <Pause className="w-6 h-6 text-gray-900" />
        ) : (
          <Play className="w-6 h-6 text-gray-900 ml-0.5" />
        )}
      </motion.button>

      {/* Volume control */}
      <div className="flex items-center gap-2">
        <button
          onClick={toggleMute}
          className="text-gray-400 hover:text-white transition-colors p-2 rounded-lg hover:bg-white/10"
        >
          {isMuted || volume === 0 ? (
            <VolumeX className="w-5 h-5" />
          ) : (
            <Volume2 className="w-5 h-5" />
          )}
        </button>

        <input
          type="range"
          min="0"
          max="1"
          step="0.01"
          value={isMuted ? 0 : volume}
          onChange={handleVolumeChange}
          className="w-20 accent-amber-500"
        />
      </div>
    </div>
  );
}





