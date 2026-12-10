import { useEffect } from 'react';
import { X } from 'lucide-react';

/** Bottom-sheet su mobile, dialog centrata su desktop */
export default function Modal({ title, onClose, children, wide = false }) {
  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const esc = (e) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', esc);
    return () => {
      document.body.style.overflow = prev;
      window.removeEventListener('keydown', esc);
    };
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center" role="dialog" aria-modal="true">
      <div className="absolute inset-0 bg-black/80" onClick={onClose} />
      <div className={`relative flex max-h-[92dvh] w-full flex-col rounded-t-3xl border border-gold-500/30 bg-ink-900 shadow-2xl sm:rounded-3xl ${wide ? 'sm:max-w-2xl' : 'sm:max-w-lg'} animate-pop`}>
        <div className="flex items-center justify-between border-b border-white/10 px-4 py-3">
          <h2 className="h-title">{title}</h2>
          <button onClick={onClose} className="rounded-full p-2 text-stone-400 hover:bg-white/10" aria-label="Chiudi">
            <X size={20} />
          </button>
        </div>
        <div className="safe-b overflow-y-auto p-4">{children}</div>
      </div>
    </div>
  );
}
