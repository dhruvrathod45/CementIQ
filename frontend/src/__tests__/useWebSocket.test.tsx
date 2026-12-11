import { act, renderHook } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { useWebSocket } from '@/hooks/useWebSocket';

class MockWebSocket {
  static readonly CONNECTING = 0;
  static readonly OPEN = 1;
  static readonly CLOSING = 2;
  static readonly CLOSED = 3;
  static instances: MockWebSocket[] = [];

  readonly url: string;
  readyState = MockWebSocket.CONNECTING;
  sent: string[] = [];
  onopen: ((event: Event) => unknown) | null = null;
  onmessage: ((event: MessageEvent) => unknown) | null = null;
  onclose: ((event: CloseEvent) => unknown) | null = null;
  onerror: ((event: Event) => unknown) | null = null;

  constructor(url: string) {
    this.url = url;
    MockWebSocket.instances.push(this);
  }

  send(message: string) {
    this.sent.push(message);
  }

  close() {
    this.readyState = MockWebSocket.CLOSED;
  }
}

describe('useWebSocket authentication', () => {
  beforeEach(() => {
    localStorage.clear();
    MockWebSocket.instances = [];
    vi.stubGlobal('WebSocket', MockWebSocket);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('sends the bearer token in an authentication frame instead of the URL', () => {
    localStorage.setItem('cementiq_access_token', 'private-access-token');
    const { unmount } = renderHook(() => useWebSocket({ path: '/ws/sensors' }));
    const socket = MockWebSocket.instances[0];

    act(() => {
      socket.readyState = MockWebSocket.OPEN;
      socket.onopen?.(new Event('open'));
    });

    expect(new URL(socket.url).pathname).toBe('/ws/sensors');
    expect(new URL(socket.url).search).toBe('');
    expect(JSON.parse(socket.sent[0])).toEqual({
      type: 'authenticate',
      token: 'private-access-token',
    });
    unmount();
  });
});
