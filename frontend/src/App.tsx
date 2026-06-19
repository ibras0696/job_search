import { QueryClientProvider } from '@tanstack/react-query';
import { RouterProvider } from 'react-router-dom';
import { AuthProvider } from '@/contexts/AuthContext';
import { DeviceProvider } from '@/contexts/DeviceContext';
import { ThemeProvider } from '@/contexts/ThemeContext';
import { queryClient } from '@/lib/hooks/queryClient';
import { router } from '@/router';

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <DeviceProvider>
          <AuthProvider>
            <RouterProvider router={router} />
          </AuthProvider>
        </DeviceProvider>
      </ThemeProvider>
    </QueryClientProvider>
  );
}
