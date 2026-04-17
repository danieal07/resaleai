export default function GlassCard({ children, className = '', hover = false }) {
  return (
    <div className={`
      bg-neural-surface-highest rounded-atelier-lg p-6
      ${hover ? 'transition-all duration-300 hover:bg-neural-surface-bright hover:shadow-[0_0_30px_rgba(0,82,255,0.08)]' : ''}
      ${className}
    `}>
      {children}
    </div>
  )
}
