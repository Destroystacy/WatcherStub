import React from 'react';

interface CardProps {
  children: React.ReactNode;
  className?: string;
  padding?: 'sm' | 'md' | 'lg';
  variant?: 'default' | 'elevated' | 'outlined';
  onClick?: () => void;
}

export const Card: React.FC<CardProps> = ({
  children,
  className = '',
  padding = 'md',
  variant = 'default',
  onClick
}) => {
  const getPaddingClass = () => {
    switch (padding) {
      case 'sm': return 'p-3';
      case 'md': return 'p-4';
      case 'lg': return 'p-6';
      default: return 'p-4';
    }
  };

  const getVariantClasses = () => {
    switch (variant) {
      case 'elevated':
        return 'bg-card border border-border shadow-lg';
      case 'outlined':
        return 'bg-transparent border-2 border-border-strong';
      default:
        return 'bg-card border border-border';
    }
  };

  const baseClasses = `
    rounded-[var(--radius)]
    transition-all duration-200
    ${getVariantClasses()}
    ${getPaddingClass()}
    ${onClick ? 'cursor-pointer hover:border-border-strong hover:shadow-lg' : ''}
    ${className}
  `.trim();

  return (
    <div className={baseClasses} onClick={onClick}>
      {children}
    </div>
  );
};

export default Card;