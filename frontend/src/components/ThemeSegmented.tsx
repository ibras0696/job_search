import { Moon, Sun } from '@phosphor-icons/react';
import { useTheme } from '@/contexts/ThemeContext';
import { cn } from '@/components/ui/cn';

// Maps to .themeseg in base.css — sidebar light/dark segmented control.

export function ThemeSegmented() {
  const { theme, setTheme } = useTheme();
  return (
    <div className="themeseg">
      <button className={cn(theme === 'light' && 'act')} onClick={() => setTheme('light')}>
        <Sun /> Светлая
      </button>
      <button className={cn(theme === 'dark' && 'act')} onClick={() => setTheme('dark')}>
        <Moon /> Тёмная
      </button>
    </div>
  );
}
