import { Component, DestroyRef, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink, RouterOutlet } from '@angular/router';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Observable, timer } from 'rxjs';
import { Auth } from '../auth';
import { SidebarComponent } from '../shared/sidebar/sidebar';
import { LanguageSwitcher } from '../shared/language-switcher/language-switcher';
import { SupportChat } from '../support-chat/support-chat';
import { I18nService } from '../i18n/i18n.service';
import { NotificationStatus } from '../notifications/notification-status';

@Component({
  selector: 'app-shell',
  imports: [CommonModule, RouterOutlet, RouterLink, SidebarComponent, LanguageSwitcher, SupportChat],
  templateUrl: './app-shell.html',
  styleUrl: './app-shell.css',
})
export class AppShell implements OnInit {
  sidebarCollapsed = false;
  readonly hasUnreadNotifications$: Observable<boolean>;

  constructor(
    private auth: Auth,
    public i18n: I18nService,
    private notificationStatus: NotificationStatus,
    private destroyRef: DestroyRef
  ) {
    this.hasUnreadNotifications$ = this.notificationStatus.hasUnread$;
  }

  ngOnInit(): void {
    this.notificationStatus.refresh();
    timer(30_000, 30_000)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() => this.notificationStatus.refresh());
  }

  get currentUser() {
    return this.auth.getCurrentUser();
  }

  toggleSidebar(): void {
    this.sidebarCollapsed = !this.sidebarCollapsed;
  }

}
