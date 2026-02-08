/**
 * Frame component - Displays AI-generated scene with Ken Burns effect
 */

import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import gsap from 'gsap';
import { Shimmer } from '../ui/Shimmer';

interface FrameProps {
  imageUrl: string | null;
  altText?: string;
}

export function Frame({ imageUrl, altText = 'Scene illustration' }: FrameProps) {
  const [isLoading, setIsLoading] = useState(true);
  const [hasError, setHasError] = useState(false);
  const imageRef = useRef<HTMLImageElement>(null);

  useEffect(() => {
    if (!imageUrl) {
      setIsLoading(false);
      setHasError(true);
      return;
    }

    setIsLoading(true);
    setHasError(false);

    const img = new Image();
    img.src = imageUrl;
    img.onload = () => setIsLoading(false);
    img.onerror = () => {
      setIsLoading(false);
      setHasError(true);
    };
  }, [imageUrl]);

  // Apply Ken Burns effect when image loads
  useEffect(() => {
    if (!isLoading && !hasError && imageRef.current) {
      const randomPan = Math.random() > 0.5 ? '5%' : '-5%';
      const randomScale = 1.05 + Math.random() * 0.1;

      gsap.fromTo(
        imageRef.current,
        {
          scale: 1,
          x: '0%',
          y: '0%',
        },
        {
          scale: randomScale,
          x: randomPan,
          y: randomPan,
          duration: 20,
          ease: 'sine.inOut',
          repeat: -1,
          yoyo: true,
        }
      );
    }
  }, [isLoading, hasError]);

  return (
    <div className="relative w-full h-full overflow-hidden bg-gray-900 rounded-xl">
      {isLoading && (
        <div className="absolute inset-0">
          <Shimmer variant="image" className="w-full h-full" />
        </div>
      )}

      {hasError && !isLoading && (
        <div className="absolute inset-0 flex items-center justify-center">
          <div className="text-center text-gray-500">
            <div className="text-6xl mb-4">🎬</div>
            <p className="text-sm">Generating scene...</p>
          </div>
        </div>
      )}

      {!isLoading && !hasError && imageUrl && (
        <motion.img
          ref={imageRef}
          src={imageUrl}
          alt={altText}
          initial={{ opacity: 0, filter: 'blur(20px)' }}
          animate={{ opacity: 1, filter: 'blur(0px)' }}
          transition={{ duration: 0.8, ease: 'easeOut' }}
          className="w-full h-full object-cover"
        />
      )}

      {/* Vignette overlay */}
      <div className="absolute inset-0 pointer-events-none bg-gradient-to-b from-transparent via-transparent to-black/40" />
    </div>
  );
}

