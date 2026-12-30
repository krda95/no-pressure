import { Injectable, inject } from '@angular/core';
import { Room, ServerMessage } from './models';
import { RoomState } from './room-state';

interface RoomConnectionHandlers {
  state: (room: Room) => void;
  error: (message: string) => void;
  closed: (message: string) => void;
  disconnected: () => void;
}

@Injectable({ providedIn: 'root' })
export class RoomConnection {
  private readonly state = inject(RoomState);

  private ws?: WebSocket;
  private reconnect?: ReturnType<typeof setTimeout>;
  private destroyed = false;
  private handlers?: RoomConnectionHandlers;

  listen(handlers: RoomConnectionHandlers) {
    this.handlers = handlers;
  }

  connect() {
    const session = this.state.session();
    if (!session || this.destroyed) return;
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const socket = new WebSocket(protocol + '//' + location.host + '/ws/' + session.roomId);
    this.ws = socket;
    socket.onopen = () => socket.send(JSON.stringify({ token: session.token }));
    socket.onmessage = (event) => {
      if (this.ws !== socket) return;
      this.handleMessage(JSON.parse(event.data) as ServerMessage);
    };
    socket.onclose = () => {
      if (this.ws !== socket) return;
      this.state.connected.set(false);
      this.handlers?.disconnected();
      if (this.state.session() && !this.destroyed)
        this.reconnect = setTimeout(() => this.connect(), 1200);
    };
  }

  private handleMessage(message: ServerMessage) {
    switch (message.type) {
      case 'state':
        this.handlers?.state(message.room);
        break;
      case 'error':
        this.handlers?.error(message.message);
        break;
      case 'closed':
        this.handlers?.closed(message.message);
        break;
    }
  }

  send(action: string, fields: Record<string, unknown> = {}) {
    this.state.error.set('');
    if (this.ws?.readyState !== WebSocket.OPEN || !this.state.connected()) {
      this.state.error.set('Brak połączenia.');
      return;
    }
    this.ws.send(JSON.stringify({ action, ...fields }));
  }

  disconnect() {
    const socket = this.ws;
    this.ws = undefined;
    socket?.close();
    clearTimeout(this.reconnect);
  }

  destroy() {
    this.destroyed = true;
    this.disconnect();
  }
}
