import { useState } from 'react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Modal } from '@/components/ui';
import { Input } from '@/components/ui';
import { useSources } from '@/lib/hooks/useSources';
import {
  useCredentials,
  useCreateCredential,
  useDeleteCredential,
  useTestCredential,
} from '@/lib/hooks/useCredentials';
import type { Source } from '@/lib/api/sources';
import type { Credential } from '@/lib/api/credentials';

// ─── Platform display config (static, keyed by source.name) ──────────────────

interface StepLink { label: string; href: string }
interface ConnectStep { n: string; text: string; link?: StepLink }
interface ConnectField {
  key: string;
  label: string;
  placeholder: string;
  secret: boolean;
  hint?: string;
  hintHref?: string;
}

interface PlatformConfig {
  label: string;
  /** accent color used for the card border, icon bg, and step numbers */
  accent: string;
  /** subtle background gradient on the modal header */
  headerGrad: string;
  tagline: string;
  icon: string;   // emoji or initials shown in the logo square
  steps: ConnectStep[];
  fields: ConnectField[];
}

const PLATFORM: Record<string, PlatformConfig> = {
  hh: {
    label: 'hh.ru',
    accent: '#d6001c',
    headerGrad: 'linear-gradient(135deg,rgba(214,0,28,.14) 0%,rgba(214,0,28,.04) 100%)',
    tagline: 'Крупнейшая платформа вакансий в России',
    icon: 'hh',
    steps: [
      {
        n: '1',
        text: 'Откройте кабинет разработчика hh.ru',
        link: { label: 'dev.hh.ru →', href: 'https://dev.hh.ru/admin' },
      },
      {
        n: '2',
        text: 'Создайте приложение и пройдите OAuth-авторизацию',
        link: {
          label: 'Документация OAuth →',
          href: 'https://github.com/hhru/api/blob/master/docs/authorization.md',
        },
      },
      {
        n: '3',
        text: 'Скопируйте access_token из ответа (действует 14 дней)',
      },
      {
        n: '4',
        text: 'Перейдите в «Мои резюме» и скопируйте ID из URL',
        link: { label: 'Мои резюме →', href: 'https://hh.ru/resume/mine' },
      },
    ],
    fields: [
      {
        key: 'api_key',
        label: 'OAuth Access Token',
        placeholder: 'paste access_token here',
        secret: true,
        hint: 'Получается через OAuth 2.0 — срок действия 14 дней',
      },
      {
        key: 'hh_resume_id',
        label: 'ID резюме на hh.ru',
        placeholder: '0123456789abcdef0123456789abcdef',
        secret: false,
        hint: 'Последняя часть URL: hh.ru/resume/{ID}',
        hintHref: 'https://hh.ru/resume/mine',
      },
    ],
  },

  superjob: {
    label: 'SuperJob',
    accent: '#1e88e5',
    headerGrad: 'linear-gradient(135deg,rgba(30,136,229,.14) 0%,rgba(30,136,229,.04) 100%)',
    tagline: 'Вторая по охвату платформа в РФ',
    icon: 'SJ',
    steps: [
      {
        n: '1',
        text: 'Создайте аккаунт разработчика на SuperJob API',
        link: { label: 'api.superjob.ru →', href: 'https://api.superjob.ru/' },
      },
      {
        n: '2',
        text: 'Создайте новое приложение в личном кабинете',
      },
      {
        n: '3',
        text: 'Скопируйте Secret Key из карточки приложения',
        link: {
          label: 'Документация API →',
          href: 'https://api.superjob.ru/info/',
        },
      },
    ],
    fields: [
      {
        key: 'api_key',
        label: 'Secret Key',
        placeholder: 'v3.r.XXXXXXXXXX.XXXXXXXXXX.XXXXXXXXXX',
        secret: true,
        hint: 'Находится в карточке приложения на api.superjob.ru',
      },
    ],
  },

  habr: {
    label: 'Habr Career',
    accent: '#65a910',
    headerGrad: 'linear-gradient(135deg,rgba(101,169,16,.14) 0%,rgba(101,169,16,.04) 100%)',
    tagline: 'IT-вакансии · публичный источник',
    icon: 'HB',
    steps: [],
    fields: [],
  },

  remoteok: {
    label: 'Remote OK',
    accent: '#7c3aed',
    headerGrad: 'linear-gradient(135deg,rgba(124,58,237,.14) 0%,rgba(124,58,237,.04) 100%)',
    tagline: 'Мировые remote-вакансии · публичный',
    icon: 'RO',
    steps: [],
    fields: [],
  },

  linkedin: {
    label: 'LinkedIn',
    accent: '#0a66c2',
    headerGrad: 'linear-gradient(135deg,rgba(10,102,194,.14) 0%,rgba(10,102,194,.04) 100%)',
    tagline: 'Поиск без авторизации · Easy Apply через аккаунт',
    icon: 'in',
    steps: [
      {
        n: '1',
        text: 'Убедитесь что профиль LinkedIn заполнен и резюме загружено',
        link: { label: 'Мой профиль →', href: 'https://www.linkedin.com/in/' },
      },
      {
        n: '2',
        text: 'Загрузите резюме в LinkedIn (нужно для Easy Apply форм)',
        link: {
          label: 'Настройки резюме →',
          href: 'https://www.linkedin.com/jobs/application-settings/',
        },
      },
      {
        n: '3',
        text: 'Введите email и пароль вашего LinkedIn аккаунта ниже',
      },
    ],
    fields: [
      {
        key: 'li_email',
        label: 'Email от LinkedIn',
        placeholder: 'you@example.com',
        secret: false,
        hint: 'Тот же email с которым вы входите на linkedin.com',
      },
      {
        key: 'api_key',
        label: 'Пароль от LinkedIn',
        placeholder: '••••••••••',
        secret: true,
        hint: 'Хранится зашифрованным (AES-256-GCM), не передаётся третьим лицам',
      },
    ],
  },
};

// Fallback config for unknown sources
function platformFor(name: string): PlatformConfig {
  if (PLATFORM[name]) return PLATFORM[name];
  const hue = name.split('').reduce((a, c) => a + c.charCodeAt(0), 0) % 360;
  return {
    label: name,
    accent: `hsl(${hue},60%,50%)`,
    headerGrad: `linear-gradient(135deg,hsla(${hue},60%,50%,.14) 0%,hsla(${hue},60%,50%,.04) 100%)`,
    tagline: '',
    icon: name.slice(0, 2).toUpperCase(),
    steps: [],
    fields: [],
  };
}

// ─── Small SVG icons ──────────────────────────────────────────────────────────

function IcoLock() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="11" width="18" height="10" rx="2" /><path d="M7 11V8a5 5 0 0 1 10 0v3" />
    </svg>
  );
}

function IcoCheck() {
  return (
    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M20 6L9 17l-5-5" />
    </svg>
  );
}

function IcoArrow() {
  return (
    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M7 17L17 7M7 7h10v10" />
    </svg>
  );
}

function IcoPlus() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M12 5v14M5 12h14" />
    </svg>
  );
}

function IcoRefresh() {
  return (
    <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" /><path d="M3 3v5h5" />
    </svg>
  );
}

// ─── Status pill ──────────────────────────────────────────────────────────────

function StatusPill({ cred, noAuth }: { cred: Credential | null; noAuth?: boolean }) {
  if (noAuth) return <Badge tone="green" dot>активен</Badge>;
  if (!cred) return <Badge tone="faint">не подключён</Badge>;
  if (cred.is_valid) return <Badge tone="green" dot>подключён</Badge>;
  return <Badge tone="red" dot>ошибка ключа</Badge>;
}

// ─── Platform-specific connect modal ─────────────────────────────────────────

interface ConnectModalProps {
  source: Source;
  cfg: PlatformConfig;
  onClose: () => void;
}

function ConnectModal({ source, cfg, onClose }: ConnectModalProps) {
  const createCred = useCreateCredential();
  const [vals, setVals] = useState<Record<string, string>>({});
  const [err, setErr] = useState('');

  const isNoAuth = source.onboarding.auth_type === 'none';

  function set(key: string, val: string) {
    setVals((p) => ({ ...p, [key]: val }));
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErr('');
    try {
      await createCred.mutateAsync({
        kind: 'source',
        provider: source.name,
        payload: vals,
      });
      onClose();
    } catch {
      setErr('Не удалось сохранить. Проверьте введённые данные и попробуйте снова.');
    }
  }

  return (
    <Modal
      open
      title=""
      onClose={onClose}
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>Отмена</Button>
          <Button
            onClick={(e: React.MouseEvent) => { void submit(e as unknown as React.FormEvent); }}
            disabled={createCred.isPending}
            style={{ background: cfg.accent, borderColor: cfg.accent, color: '#fff' }}
          >
            <IcoCheck />
            {createCred.isPending ? 'Подключаем...' : isNoAuth ? 'Активировать' : 'Сохранить и проверить'}
          </Button>
        </>
      }
    >
      {/* Platform header */}
      <div style={{
        display: 'flex', alignItems: 'center', gap: 14,
        padding: '18px 20px 16px',
        margin: '-20px -20px 20px',
        background: cfg.headerGrad,
        borderBottom: '1px solid var(--border)',
        borderRadius: '12px 12px 0 0',
      }}>
        <span style={{
          width: 44, height: 44, borderRadius: 11,
          background: cfg.accent,
          color: '#fff',
          display: 'grid', placeItems: 'center',
          fontSize: 13, fontWeight: 800, letterSpacing: '-0.02em',
          flexShrink: 0,
        }}>
          {cfg.icon.toUpperCase()}
        </span>
        <div>
          <div style={{ fontWeight: 700, fontSize: 16 }}>{cfg.label}</div>
          <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 2 }}>{cfg.tagline}</div>
        </div>
        <span style={{
          marginLeft: 'auto', fontSize: 10, fontWeight: 700, letterSpacing: '.1em',
          textTransform: 'uppercase',
          background: `${cfg.accent}22`,
          color: cfg.accent,
          border: `1px solid ${cfg.accent}44`,
          padding: '3px 9px', borderRadius: 99,
        }}>
          {source.onboarding.auth_type === 'oauth2' ? 'OAuth 2.0'
            : source.onboarding.auth_type === 'api_key' ? 'API Key'
            : 'Публичный'}
        </span>
      </div>

      {/* No-auth: simple confirmation */}
      {isNoAuth ? (
        <div style={{ fontSize: 13.5, color: 'var(--muted)', lineHeight: 1.6 }}>
          <p style={{ margin: 0 }}>
            <strong style={{ color: 'var(--text)' }}>{cfg.label}</strong> — публичный источник без авторизации.
            Поиск вакансий будет доступен сразу после активации.
          </p>
          <div style={{ display: 'flex', gap: 16, marginTop: 16 }}>
            <CapBadge on={source.capabilities.can_read} label="Поиск" />
            <CapBadge on={source.capabilities.can_apply} label="Авто-отклики" />
            {source.capabilities.rate_limit_per_min && (
              <CapBadge on label={`${source.capabilities.rate_limit_per_min} req/min`} />
            )}
          </div>
          {source.onboarding.docs_url && (
            <a
              href={source.onboarding.docs_url}
              target="_blank"
              rel="noopener noreferrer"
              style={{ display: 'inline-flex', alignItems: 'center', gap: 5, marginTop: 14, fontSize: 12.5, color: cfg.accent, textDecoration: 'none' }}
            >
              Каталог вакансий <IcoArrow />
            </a>
          )}
        </div>
      ) : (
        <form onSubmit={(e) => { void submit(e); }}>
          {/* Steps */}
          {cfg.steps.length > 0 && (
            <div style={{ marginBottom: 20 }}>
              <div style={{ fontSize: 11, fontWeight: 700, letterSpacing: '.1em', textTransform: 'uppercase', color: 'var(--muted)', marginBottom: 10 }}>
                Как получить ключ
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 9 }}>
                {cfg.steps.map((step) => (
                  <div key={step.n} style={{ display: 'flex', gap: 10, alignItems: 'flex-start' }}>
                    <span style={{
                      width: 22, height: 22, borderRadius: 99, flexShrink: 0,
                      background: `${cfg.accent}18`,
                      border: `1.5px solid ${cfg.accent}55`,
                      color: cfg.accent,
                      display: 'grid', placeItems: 'center',
                      fontSize: 11, fontWeight: 800,
                    }}>
                      {step.n}
                    </span>
                    <span style={{ fontSize: 13, color: 'var(--text)', lineHeight: 1.5, paddingTop: 3, flex: 1 }}>
                      {step.text}
                      {step.link && (
                        <>
                          {' '}
                          <a
                            href={step.link.href}
                            target="_blank"
                            rel="noopener noreferrer"
                            style={{ color: cfg.accent, textDecoration: 'none', fontWeight: 600, display: 'inline-flex', alignItems: 'center', gap: 3 }}
                          >
                            {step.link.label} <IcoArrow />
                          </a>
                        </>
                      )}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Divider */}
          <div style={{ height: 1, background: 'var(--border)', margin: '0 0 18px' }} />

          {/* Fields */}
          {cfg.fields.map((f) => (
            <div key={f.key} style={{ marginBottom: 14 }}>
              <Input
                label={f.label}
                type={f.secret ? 'password' : 'text'}
                placeholder={f.placeholder}
                value={vals[f.key] ?? ''}
                onChange={(e) => set(f.key, e.target.value)}
                autoComplete={f.secret ? 'off' : 'on'}
              />
              {f.hint && (
                <div style={{ marginTop: 5, fontSize: 11.5, color: 'var(--muted)', display: 'flex', alignItems: 'center', gap: 4 }}>
                  {f.hintHref ? (
                    <a href={f.hintHref} target="_blank" rel="noopener noreferrer"
                      style={{ color: cfg.accent, display: 'inline-flex', alignItems: 'center', gap: 3, textDecoration: 'none' }}>
                      {f.hint} <IcoArrow />
                    </a>
                  ) : (
                    <span><IcoLock /> {f.hint}</span>
                  )}
                </div>
              )}
            </div>
          ))}
        </form>
      )}

      {err && (
        <div style={{
          marginTop: 12, padding: '8px 12px', borderRadius: 8,
          fontSize: 12.5, color: 'var(--danger)',
          background: 'rgba(220,50,50,.08)',
          border: '1px solid rgba(220,50,50,.2)',
        }}>
          {err}
        </div>
      )}
    </Modal>
  );
}

function CapBadge({ on, label }: { on: boolean; label: string }) {
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 4,
      fontSize: 11.5, padding: '3px 9px', borderRadius: 99,
      background: on ? 'rgba(22,179,100,.1)' : 'rgba(255,255,255,.04)',
      color: on ? 'var(--ok)' : 'var(--muted)',
      border: `1px solid ${on ? 'rgba(22,179,100,.25)' : 'var(--border)'}`,
    }}>
      {on ? '✓' : '✗'} {label}
    </span>
  );
}

// ─── Source platform card ─────────────────────────────────────────────────────

interface SourceCardProps { source: Source; cred: Credential | null }

function SourceCard({ source, cred }: SourceCardProps) {
  const deleteCred = useDeleteCredential();
  const testCred   = useTestCredential();
  const [modal,         setModal]         = useState(false);
  const [testResult,    setTestResult]    = useState<{ is_valid: boolean; detail: string | null } | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const cfg     = platformFor(source.name);
  const noAuth  = source.onboarding.auth_type === 'none';
  const isOk    = noAuth || (!!cred && cred.is_valid);
  const hasKey  = noAuth || !!cred;

  async function handleTest() {
    if (!cred) return;
    setTestResult(null);
    const r = await testCred.mutateAsync(cred.id);
    if (r) setTestResult({ is_valid: r.is_valid, detail: r.detail });
  }

  async function handleDelete() {
    if (!cred) return;
    await deleteCred.mutateAsync(cred.id);
    setConfirmDelete(false);
    setTestResult(null);
  }

  return (
    <div style={{
      background: 'var(--surface)',
      border: `1px solid ${isOk ? `${cfg.accent}30` : 'var(--border)'}`,
      borderRadius: 14,
      padding: '18px 20px',
      display: 'flex',
      flexDirection: 'column',
      gap: 14,
      transition: 'border-color .2s',
    }}>
      {/* Header row */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <span style={{
          width: 40, height: 40, borderRadius: 10,
          background: cfg.accent,
          color: '#fff',
          display: 'grid', placeItems: 'center',
          fontSize: 12, fontWeight: 800,
          flexShrink: 0,
        }}>
          {cfg.icon.toUpperCase()}
        </span>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <span style={{ fontWeight: 700, fontSize: 15 }}>{cfg.label}</span>
            <StatusPill cred={cred} noAuth={noAuth} />
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 2 }}>{cfg.tagline}</div>
        </div>
      </div>

      {/* Capabilities row */}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
        <CapBadge on={source.capabilities.can_read}  label="Поиск" />
        <CapBadge on={source.capabilities.can_apply} label="Отклики" />
        {source.capabilities.rate_limit_per_min && (
          <CapBadge on label={`${source.capabilities.rate_limit_per_min} req/min`} />
        )}
      </div>

      {/* Key display (for sources with credentials) */}
      {!noAuth && (
        <div style={{
          display: 'flex', alignItems: 'center', gap: 7,
          fontSize: 12.5, color: cred ? (cred.is_valid ? 'var(--text)' : 'var(--danger)') : 'var(--muted)',
        }}>
          <IcoLock />
          <span style={{ fontFamily: 'monospace', letterSpacing: '.06em' }}>
            {cred ? (cred.masked ?? '••••••••') : 'ключ не добавлен'}
          </span>
        </div>
      )}

      {/* Test result */}
      {testResult !== null && (
        <div style={{
          padding: '6px 10px', borderRadius: 7, fontSize: 12,
          color: testResult.is_valid ? 'var(--ok)' : 'var(--danger)',
          background: testResult.is_valid ? 'rgba(22,179,100,.08)' : 'rgba(220,50,50,.08)',
          border: `1px solid ${testResult.is_valid ? 'rgba(22,179,100,.2)' : 'rgba(220,50,50,.2)'}`,
        }}>
          {testResult.is_valid ? '✓ Ключ работает' : `✗ ${testResult.detail ?? 'Ключ недействителен'}`}
        </div>
      )}

      {/* Action buttons */}
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 'auto' }}>
        {!hasKey ? (
          <Button size="sm" onClick={() => setModal(true)} style={{ background: cfg.accent, borderColor: cfg.accent, color: '#fff', gap: 5 }}>
            <IcoPlus /> Подключить
          </Button>
        ) : (
          <>
            {!noAuth && (
              <Button size="sm" variant="secondary" onClick={handleTest} disabled={testCred.isPending} style={{ gap: 4 }}>
                <IcoCheck /> {testCred.isPending ? '...' : 'Тест'}
              </Button>
            )}
            {!noAuth && (
              <Button size="sm" variant="ghost" onClick={() => setModal(true)} style={{ gap: 4 }}>
                <IcoRefresh /> {cred?.is_valid ? 'Обновить' : 'Исправить'}
              </Button>
            )}
            {!noAuth && !confirmDelete && (
              <Button size="sm" variant="ghost" onClick={() => setConfirmDelete(true)} style={{ color: 'var(--danger)', marginLeft: 'auto' }}>
                Отключить
              </Button>
            )}
            {!noAuth && confirmDelete && (
              <>
                <Button size="sm" variant="danger" onClick={handleDelete} disabled={deleteCred.isPending} style={{ marginLeft: 'auto' }}>
                  {deleteCred.isPending ? '...' : 'Подтвердить'}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setConfirmDelete(false)}>Нет</Button>
              </>
            )}
          </>
        )}
      </div>

      {modal && (
        <ConnectModal source={source} cfg={cfg} onClose={() => setModal(false)} />
      )}
    </div>
  );
}

// ─── LLM credential card ──────────────────────────────────────────────────────

function LlmCredCard({ cred }: { cred: Credential }) {
  const testCred   = useTestCredential();
  const deleteCred = useDeleteCredential();
  const [testResult,    setTestResult]    = useState<{ is_valid: boolean; detail: string | null } | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const providerColors: Record<string, string> = {
    openai: '#10a37f', anthropic: '#d97706', deepseek: '#2563eb',
    timeweb: '#7c3aed', custom: '#475569',
  };
  const accent = providerColors[cred.provider] ?? '#475569';
  const metaModel = typeof cred.meta?.['model'] === 'string' ? cred.meta['model'] : null;

  async function handleTest() {
    setTestResult(null);
    const r = await testCred.mutateAsync(cred.id);
    if (r) setTestResult({ is_valid: r.is_valid, detail: r.detail });
  }

  return (
    <div style={{
      background: 'var(--surface)',
      border: `1px solid ${cred.is_valid ? `${accent}30` : 'var(--border)'}`,
      borderRadius: 14, padding: '18px 20px',
      display: 'flex', flexDirection: 'column', gap: 14,
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <span style={{ width: 40, height: 40, borderRadius: 10, background: accent, color: '#fff', display: 'grid', placeItems: 'center', fontSize: 12, fontWeight: 800, flexShrink: 0 }}>
          {cred.provider.slice(0, 2).toUpperCase()}
        </span>
        <div style={{ flex: 1 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span style={{ fontWeight: 700, fontSize: 15 }}>{cred.provider}</span>
            <StatusPill cred={cred} />
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 2 }}>{metaModel ?? 'LLM провайдер'}</div>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 7, fontSize: 12.5, color: 'var(--muted)' }}>
        <IcoLock />
        <span style={{ fontFamily: 'monospace', letterSpacing: '.06em' }}>{cred.masked ?? '••••••••'}</span>
      </div>

      {testResult !== null && (
        <div style={{ padding: '6px 10px', borderRadius: 7, fontSize: 12, color: testResult.is_valid ? 'var(--ok)' : 'var(--danger)', background: testResult.is_valid ? 'rgba(22,179,100,.08)' : 'rgba(220,50,50,.08)' }}>
          {testResult.is_valid ? '✓ Ключ работает' : `✗ ${testResult.detail ?? 'Недействителен'}`}
        </div>
      )}

      <div style={{ display: 'flex', gap: 6, marginTop: 'auto' }}>
        <Button size="sm" variant="secondary" onClick={handleTest} disabled={testCred.isPending} style={{ gap: 4 }}>
          <IcoCheck /> {testCred.isPending ? '...' : 'Тест'}
        </Button>
        {confirmDelete ? (
          <>
            <Button size="sm" variant="danger" onClick={() => deleteCred.mutateAsync(cred.id)} disabled={deleteCred.isPending} style={{ marginLeft: 'auto' }}>
              {deleteCred.isPending ? '...' : 'Удалить'}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setConfirmDelete(false)}>Нет</Button>
          </>
        ) : (
          <Button size="sm" variant="ghost" onClick={() => setConfirmDelete(true)} style={{ color: 'var(--danger)', marginLeft: 'auto' }}>
            Удалить
          </Button>
        )}
      </div>
    </div>
  );
}

// ─── Skeletons ────────────────────────────────────────────────────────────────

function SkeletonCard() {
  return (
    <div style={{ background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 14, padding: '18px 20px', opacity: .45 }}>
      <div style={{ display: 'flex', gap: 12, marginBottom: 14 }}>
        <div style={{ width: 40, height: 40, borderRadius: 10, background: 'var(--surface2)' }} />
        <div style={{ flex: 1 }}>
          <div style={{ height: 16, background: 'var(--surface2)', borderRadius: 6, width: '55%', marginBottom: 7 }} />
          <div style={{ height: 12, background: 'var(--surface2)', borderRadius: 5, width: '75%' }} />
        </div>
      </div>
      <div style={{ height: 24, background: 'var(--surface2)', borderRadius: 6, width: '45%', marginBottom: 12 }} />
      <div style={{ height: 32, background: 'var(--surface2)', borderRadius: 8, width: '36%' }} />
    </div>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export function SourcesPage() {
  const { data: sources, isLoading: sourcesLoading } = useSources();
  const { data: credsEnvelope, isLoading: credsLoading } = useCredentials();

  const loading   = sourcesLoading || credsLoading;
  const allSources = sources ?? [];
  const allCreds   = credsEnvelope?.data ?? [];
  const sourceCreds = allCreds.filter((c) => c.kind === 'source');
  const llmCreds    = allCreds.filter((c) => c.kind === 'llm');

  function credForSource(s: Source): Credential | null {
    return sourceCreds.find((c) => c.provider.toLowerCase() === s.name.toLowerCase()) ?? null;
  }

  const connectedCount = sourceCreds.filter((c) => c.is_valid).length;
  const totalCreds     = sourceCreds.length;

  return (
    <>
      <PageHeader
        crumb="Настройка"
        title="Источники и ключи"
        sub={loading ? undefined : totalCreds > 0 ? `${connectedCount} из ${totalCreds} валидны` : 'Нет активных подключений'}
      />

      {/* ── Площадки вакансий ── */}
      <div className="sg-h">
        <h2>Площадки вакансий</h2>
        <span className="hint">Авто-отклик легален только через официальный API платформы</span>
      </div>

      {loading ? (
        <div className="conn-grid">
          <SkeletonCard /><SkeletonCard /><SkeletonCard />
        </div>
      ) : allSources.length === 0 ? (
        <div style={{ color: 'var(--muted)', fontSize: 14, padding: '24px 0' }}>
          Нет доступных источников. Проверьте соединение с сервером.
        </div>
      ) : (
        <div className="conn-grid">
          {allSources.map((s) => (
            <SourceCard key={s.name} source={s} cred={credForSource(s)} />
          ))}
        </div>
      )}

      {/* ── AI-провайдеры ── */}
      <div className="sg-h" style={{ marginTop: 32 }}>
        <h2>AI-провайдеры</h2>
        <span className="hint">Bring-your-own-key · ключ хранится зашифрованным (AES-256-GCM)</span>
      </div>

      {loading ? (
        <div className="conn-grid"><SkeletonCard /></div>
      ) : llmCreds.length === 0 ? (
        <div style={{ color: 'var(--muted)', fontSize: 14, padding: '24px 0' }}>
          AI-ключи не добавлены. Добавьте их в разделе «Настройки».
        </div>
      ) : (
        <div className="conn-grid">
          {llmCreds.map((c) => <LlmCredCard key={c.id} cred={c} />)}
        </div>
      )}
    </>
  );
}
