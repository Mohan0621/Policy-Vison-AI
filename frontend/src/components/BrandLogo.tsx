import React from 'react';

/**
 * Signature Serko / AgentOps Vector Path
 * Matches D:\Mohan\agentops\agentops\src\main\java\com\agentops\UI\Views\UITheme.java
 * viewBox: 0 0 32 37
 */
export const SERKO_LOGO_PATH =
  'M27.42 21.21V15.79C27.42 9.40 22.22 4.21 15.81 4.21C9.41 4.21 4.21 9.40 4.21 15.79V21.21C4.21 27.60 9.41 32.79 15.81 32.79V36.99C7.22 36.99 0.22 30.14 0.01 21.61L0 21.21V15.79C0 7.08 7.08 0.01 15.81 0.01C24.55 0.01 31.63 7.08 31.63 15.79V21.21L31.62 21.61C31.41 30.14 24.41 36.99 15.81 36.99V32.79C22.22 32.79 27.42 27.60 27.42 21.21Z M19.28 25.39C20.17 24.97 21.24 25.35 21.66 26.24C22.08 27.13 21.70 28.20 20.81 28.62C19.35 29.31 17.71 29.69 15.98 29.69C14.25 29.69 12.60 29.31 11.14 28.62C10.25 28.20 9.87 27.13 10.29 26.24C10.72 25.35 11.78 24.97 12.68 25.39C13.66 25.86 14.78 26.12 15.98 26.12C17.18 26.12 18.30 25.86 19.28 25.39Z';

export interface BrandLogoMarkProps {
  size?: number;
  className?: string;
  variant?: 'current' | 'dark' | 'light' | 'gradient';
}

export const BrandLogoMark: React.FC<BrandLogoMarkProps> = ({
  size = 20,
  className = '',
  variant = 'current',
}) => {
  const height = Math.round(size * (37 / 31.63));
  const gradientId = 'agentops-logo-grad';

  let fillValue = 'currentColor';
  if (variant === 'dark') fillValue = '#000000';
  if (variant === 'light') fillValue = '#FFFFFF';
  if (variant === 'gradient') fillValue = `url(#${gradientId})`;

  return (
    <svg
      width={size}
      height={height}
      viewBox="0 0 32 37"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={`shrink-0 ${className}`}
      aria-label="AgentOps PolicyVision Logo"
    >
      {variant === 'gradient' && (
        <defs>
          <linearGradient id={gradientId} x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#FF8C51" />
            <stop offset="35%" stopColor="#F56293" />
            <stop offset="70%" stopColor="#CF69E0" />
            <stop offset="100%" stopColor="#1B98F2" />
          </linearGradient>
        </defs>
      )}
      <path d={SERKO_LOGO_PATH} fill={fillValue} />
    </svg>
  );
};

export interface BrandWordmarkProps {
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl';
  lightOnDark?: boolean;
  className?: string;
}

export const BrandWordmark: React.FC<BrandWordmarkProps> = ({
  size = 'sm',
  lightOnDark = false,
  className = '',
}) => {
  const sizeClasses = {
    xs: 'text-xs',
    sm: 'text-xs sm:text-sm',
    md: 'text-[15px]',
    lg: 'text-base',
    xl: 'text-xl',
  }[size];

  return (
    <span
      className={`inline-flex items-center font-bold tracking-tight select-none ${sizeClasses} ${className}`}
    >
      <span className={lightOnDark ? 'text-white' : 'text-[#000000]'}>
        PolicyVision
      </span>
      <span className="text-[#FF8C51] font-extrabold mx-[0.5px]">.</span>
      <span className="horizon-gradient-text font-extrabold">ai</span>
    </span>
  );
};

interface BrandPillProps {
  onClick?: () => void;
  className?: string;
  size?: 'sm' | 'md';
}

export const BrandPill: React.FC<BrandPillProps> = ({
  onClick,
  className = '',
  size = 'sm',
}) => {
  return (
    <div
      onClick={onClick}
      className={`flex items-center space-x-2 bg-white/95 px-3.5 py-1.5 rounded-full border border-black/[0.08] shadow-[0_2px_8px_rgba(0,0,0,0.04)] hover:border-black/[0.14] hover:shadow-[0_4px_12px_rgba(0,0,0,0.08)] hover:-translate-y-0.5 transition-all cursor-pointer group select-none ${className}`}
    >
      <BrandLogoMark
        size={size === 'sm' ? 14 : 16}
        variant="dark"
        className="group-hover:scale-105 transition-transform"
      />
      <BrandWordmark size={size === 'sm' ? 'sm' : 'md'} />
    </div>
  );
};
