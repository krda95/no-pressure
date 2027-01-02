import { Injectable, inject, signal } from '@angular/core';
import { Player, RoomTab } from '../../core/models';
import { RoomConnection } from '../../core/room-connection';
import { RoomState } from '../../core/room-state';

@Injectable({ providedIn: 'root' })
export class RoomUi {
  private readonly state = inject(RoomState);
  private readonly connection = inject(RoomConnection);

  newPassword = signal('');

  roomTab = signal<RoomTab>('main');

  roomSettingsOpen = signal(false);

  shareOpen = signal(false);

  shareQrError = signal(false);

  private shareTrigger = 'room-share-button';
  openPlayer = signal<string | null>(null);

  inviteCopied = signal(false);

  inviteOrigin = signal(location.origin);

  selectRoomTab(tab: RoomTab) {
    this.roomTab.set(tab);
    this.closeRoomSettings();
    this.closeShare();
  }

  onRoomTabKey(event: KeyboardEvent) {
    const tabs: RoomTab[] = ['main', 'players', 'results'];
    let tab: RoomTab;
    if (event.key === 'ArrowRight' || event.key === 'ArrowLeft')
      tab =
        tabs[
          (tabs.indexOf(this.roomTab()) + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) %
            tabs.length
        ];
    else if (event.key === 'Home') tab = 'main';
    else if (event.key === 'End') tab = 'results';
    else return;
    event.preventDefault();
    this.selectRoomTab(tab);
    document.getElementById('room-' + tab + '-tab')?.focus();
  }

  closeRoomSettings(focus = false) {
    const wasOpen = this.roomSettingsOpen();
    this.roomSettingsOpen.set(false);
    this.newPassword.set('');
    if (focus && wasOpen) document.getElementById('room-settings-button')?.focus();
  }

  toggleRoomSettings() {
    this.closeShare();
    this.roomSettingsOpen.set(!this.roomSettingsOpen());
    this.newPassword.set('');
  }

  toggleShare() {
    this.closeRoomSettings();
    this.shareTrigger = 'room-share-button';
    this.shareOpen.set(!this.shareOpen());
    this.shareQrError.set(false);
  }

  openShareFromLobby(event: MouseEvent) {
    // The outside-click handler would otherwise close the popover this click opens.
    event.stopPropagation();
    this.closeRoomSettings();
    this.shareTrigger = 'lobby-invite-button';
    this.shareOpen.set(true);
    this.shareQrError.set(false);
    setTimeout(() => document.getElementById('room-share-copy')?.focus());
  }

  closeShare(focus = false) {
    const wasOpen = this.shareOpen();
    this.shareOpen.set(false);
    if (focus && wasOpen) document.getElementById(this.shareTrigger)?.focus();
  }

  closeRoomPopovers() {
    this.closeRoomSettings(true);
    this.closeShare(true);
  }

  dismissRoomPopovers(event: MouseEvent) {
    if (
      this.roomSettingsOpen() &&
      (!(event.target instanceof Element) || !event.target.closest('.room-settings'))
    )
      this.closeRoomSettings();
    if (
      this.shareOpen() &&
      (!(event.target instanceof Element) || !event.target.closest('.room-share'))
    )
      this.closeShare();
  }

  invite() {
    const url = new URL(this.inviteOrigin());
    url.searchParams.set('room', this.state.room()?.id ?? '');
    return url.toString();
  }

  inviteQr() {
    return '/api/invite-qr?url=' + encodeURIComponent(this.invite());
  }

  async copyInvite() {
    try {
      if (navigator.clipboard) await navigator.clipboard.writeText(this.invite());
      else {
        const el = document.createElement('textarea');
        el.value = this.invite();
        document.body.appendChild(el);
        el.select();
        if (!document.execCommand('copy')) throw Error();
        el.remove();
      }
      this.inviteCopied.set(true);
      setTimeout(() => this.inviteCopied.set(false), 1800);
    } catch {
      this.state.error.set('Skopiuj link ręcznie.');
    }
  }

  close() {
    if (confirm('Zakończyć pokój? Wszystkie dane zostaną bezpowrotnie usunięte.'))
      this.connection.send('close');
  }

  remove(player: Player) {
    if (confirm('Usunąć ' + player.nickname + '?'))
      this.connection.send('remove', { player: player.id });
  }

  // Skipping somebody who is offline is routine; skipping a reachable player may be a slip.
  confirmSkip(playerId: string, consequence: string) {
    const player = this.state.room()?.players.find((p) => p.id === playerId);
    return (
      !player?.connected ||
      confirm(`Pominąć gracza ${player.nickname}?\n\nTa osoba jest online. ${consequence}`)
    );
  }

  transfer(player: Player) {
    if (confirm('Przekazać rolę administratora: ' + player.nickname + '?'))
      this.connection.send('transfer', { player: player.id });
  }
}
