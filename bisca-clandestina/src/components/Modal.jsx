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
      <div className="absolute inset-0 bg-ink-950/80 backdrop-blur-sm" onClick={onClose} />
      <div className={`relative flex max-h-[92dvh] w-full flex-col rounded-t-[32px] border border-white/10 bg-ink-900 shadow-2xl shadow-black sm:rounded-[32px] ${wide ? 'sm:max-w-2xl' : 'sm:max-w-lg'} animate-pop`}>
        <div className="mx-auto mt-2.5 h-1.5 w-10 rounded-full bg-white/20 sm:hidden" />
        <div className="flex items-center justify-between px-5 pb-2 pt-3">
          <h2 className="font-display text-2xl uppercase tracking-wide text-gradient">{title}</h2>
          <button onClick={onClose} className="rounded-full bg-white/[0.06] p-2 text-stone-300 hover:bg-white/10" aria-label="Chiudi">
            <X size={20} />
          </button>
        </div>
        <div className="safe-b overflow-y-auto px-5 pb-5 pt-2">{children}</div>
      </div>
    </div>
  );
}
