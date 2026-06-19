import { useState } from 'react';
import { Button, Card, CardBody, CardHead, Input, Tabs } from '@/components/ui';

// Sprint-0 placeholder for auth. Built 1:1 from design/app/auth.html (split
// brand panel + login/register/moderation) in Sprint 1. Inputs are non-wired.

export function AuthPage() {
  const [mode, setMode] = useState('login');
  return (
    <div className="auth-scaffold">
      <Card className="auth-card">
        <CardHead title="JobPilot" />
        <CardBody>
          <Tabs
            items={[
              { id: 'login', label: 'Вход' },
              { id: 'register', label: 'Регистрация' },
            ]}
            active={mode}
            onChange={setMode}
          />
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16, marginTop: 16 }}>
            <Input label="Email" type="email" placeholder="you@example.com" />
            <Input label="Пароль" type="password" placeholder="••••••••" />
            {/* MOCK-MOCK: wire to POST /auth/login and /auth/register (docs/api/auth.md) */}
            <Button>{mode === 'login' ? 'Войти' : 'Создать аккаунт'}</Button>
          </div>
        </CardBody>
      </Card>
    </div>
  );
}
