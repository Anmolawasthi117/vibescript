/**
 * Shimmer loading placeholder component
 */



interface ShimmerProps {
  variant?: 'text' | 'image' | 'card';
  width?: string;
  height?: string;
  className?: string;
}

export function Shimmer({ variant = 'text', width, height, className = '' }: ShimmerProps) {
  const getVariantStyles = () => {
    switch (variant) {
      case 'text':
        return 'h-4 rounded';
      case 'image':
        return 'aspect-[2/3] rounded-lg';
      case 'card':
        return 'h-48 rounded-xl';
      default:
        return '';
    }
  };

  return (
    <div
      className={`
        relative overflow-hidden bg-gray-800/50
        ${getVariantStyles()}
        ${className}
      `}
      style={{ width, height }}
    >
      <div className="absolute inset-0 shimmer-animation" />
    </div>
  );
}

