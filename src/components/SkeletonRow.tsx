import React from 'react';

interface SkeletonRowProps {
  columns?: number;
  height?: string;
  className?: string;
}

export const SkeletonRow: React.FC<SkeletonRowProps> = ({
  columns = 3,
  height = 'h-4',
  className = ''
}) => {
  return (
    <div className={`animate-pulse ${className}`}>
      <div className="flex items-center space-x-4 p-4">
        <div className="rounded-full bg-border w-10 h-10"></div>
        <div className="flex-1 space-y-2">
          <div className={`bg-border rounded ${height} w-3/4`}></div>
          <div className={`bg-border rounded h-3 w-1/2`}></div>
        </div>
        <div className="flex space-x-2">
          {Array.from({ length: columns - 1 }).map((_, i) => (
            <div key={i} className={`bg-border rounded ${height} w-16`}></div>
          ))}
        </div>
      </div>
    </div>
  );
};

export const SkeletonTable: React.FC<{ rows?: number }> = ({ rows = 5 }) => {
  return (
    <div className="space-y-1">
      {Array.from({ length: rows }).map((_, i) => (
        <SkeletonRow key={i} />
      ))}
    </div>
  );
};

export const SkeletonCard: React.FC<{ className?: string }> = ({ className = '' }) => {
  return (
    <div className={`animate-pulse bg-card rounded-[var(--radius)] p-4 ${className}`}>
      <div className="space-y-3">
        <div className="h-4 bg-border rounded w-1/4"></div>
        <div className="space-y-2">
          <div className="h-3 bg-border rounded w-full"></div>
          <div className="h-3 bg-border rounded w-5/6"></div>
          <div className="h-3 bg-border rounded w-3/4"></div>
        </div>
        <div className="flex space-x-2 pt-2">
          <div className="h-8 bg-border rounded w-20"></div>
          <div className="h-8 bg-border rounded w-16"></div>
        </div>
      </div>
    </div>
  );
};

export default SkeletonRow;